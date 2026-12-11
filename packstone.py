#!/usr/bin/env python3

"""
It'll all beokay - openstack-config edition.

Manage openstack-config environments, modelled on stackhpc/beokay:

    <base-path>/
    ├── openstack-config.sh       # source this to work in the environment
    ├── extra-requirements.txt    # extra pip packages, reused by 'rebuild'
    ├── src/openstack-config/     # git checkout
    └── venvs/openstack-config/   # python virtualenv
"""

import argparse
import os
import os.path
import shlex
import shutil
import subprocess
import sys

NAME = "openstack-config"
ENV_SCRIPT = f"{NAME}.sh"


def add_base_path(parser, required=False):
    parser.add_argument("--base-path", required=required,
                        default=None if required else os.getcwd(),
                        help="Path to base of openstack-config environment")


def add_venv_args(parser):
    parser.add_argument("--python", default="python3", help="Python "
                        "executable to use to create the virtual environment")
    parser.add_argument("--pip-package", action="append", default=[],
                        help="Additional pip package to install, e.g. "
                             "python-cloudkittyclient. May be repeated. "
                             "Recorded so that 'rebuild' reinstalls it")
    parser.add_argument("--no-galaxy", action="store_true",
                        help="Don't install Ansible Galaxy collections")


def parse_args():
    description = "Manage openstack-config environments"
    parser = argparse.ArgumentParser(description=description)
    subparsers = parser.add_subparsers(help="Actions", dest="action")

    create_parser = subparsers.add_parser(
        "create", help="Create an openstack-config environment")
    add_base_path(create_parser, required=True)
    create_parser.add_argument("--repo", required=True,
                               help="openstack-config repository URL")
    create_parser.add_argument("--branch", default=None,
                               help="Branch, optional. If not provided, the "
                                    "default branch of the repository will be "
                                    "used.")
    create_parser.add_argument("--git-ssh-key", default=None,
                               help="Path to an SSH key to use for Git pulls")
    add_venv_args(create_parser)
    create_parser.add_argument("--vault-password-file",
                               help="Path to an Ansible Vault password file "
                                    "(or executable script printing the "
                                    "password), exported in "
                                    "openstack-config.sh as "
                                    "ANSIBLE_VAULT_PASSWORD_FILE")
    create_parser.add_argument("--openrc",
                               help="Path to an OpenStack openrc file to "
                                    "source in openstack-config.sh")
    create_parser.add_argument("-y", "--yes", action="store_true",
                               help="Don't ask before overwriting an existing "
                                    "base path")

    rebuild_parser = subparsers.add_parser(
        "rebuild", help="Recreate the virtual environment of an existing "
                        "environment, e.g. after a Python upgrade or a "
                        "requirements bump. The checkout is left untouched")
    add_base_path(rebuild_parser)
    add_venv_args(rebuild_parser)

    run_parser = subparsers.add_parser(
        "run", help="Run a command in an openstack-config environment, from "
                    "the checkout, e.g. 'run -- tools/openstack-config -e prod'")
    add_base_path(run_parser)
    run_parser.add_argument("command", nargs=argparse.REMAINDER)

    destroy_parser = subparsers.add_parser(
        "destroy", help="Destroy an openstack-config environment")
    add_base_path(destroy_parser)
    destroy_parser.add_argument("-y", "--yes", action="store_true",
                                help="Don't ask for confirmation")

    parsed_args = parser.parse_args()

    if parsed_args.action is None:
        parser.print_help()
        sys.exit(1)

    if parsed_args.action == "run":
        if parsed_args.command[:1] == ["--"]:
            parsed_args.command = parsed_args.command[1:]
        if not parsed_args.command:
            run_parser.error("a command to run is required")

    return parsed_args


def log(msg):
    print(f"==> {msg}", flush=True)


def get_path(parsed_args, *args):
    """Return an absolute path, given a path relative to the base."""
    base_path = os.path.abspath(parsed_args.base_path)
    return os.path.join(base_path, *args)


def src_path(parsed_args, *args):
    return get_path(parsed_args, "src", NAME, *args)


def venv_path(parsed_args, *args):
    return get_path(parsed_args, "venvs", NAME, *args)


def check_env(parsed_args):
    if not os.path.isdir(src_path(parsed_args)):
        sys.exit(f"No {NAME} environment found at "
                 f"'{get_path(parsed_args)}'")


def ensure_paths(parsed_args):
    mode = 0o700
    base_path = get_path(parsed_args)
    if os.path.exists(base_path) and os.listdir(base_path):
        if not parsed_args.yes:
            overwrite = input(f"'{base_path}' already exists. Do you want to "
                              "overwrite it? [Y/N]: ")
            if overwrite.lower() not in ['y', 'yes']:
                print("Exiting due to existing directory.")
                sys.exit(0)
        shutil.rmtree(base_path)
    os.makedirs(base_path, mode, exist_ok=True)
    for path in ("src", "venvs"):
        path = get_path(parsed_args, path)
        if not os.path.exists(path):
            os.mkdir(path, mode)


def git_clone(repo, branch, path, ssh_key):
    if ssh_key:
        ssh_key = shlex.quote(os.path.abspath(ssh_key))
        os.environ["GIT_SSH_COMMAND"] = f"ssh -i {ssh_key} -o IdentitiesOnly=yes"
    cmd = ["git", "clone"]
    if branch:
        cmd.extend(["--branch", branch])
    cmd.extend(["--", repo, path])
    log(f"Cloning {repo}" + (f" ({branch})" if branch else ""))
    subprocess.check_call(cmd)


def clone_openstack_config(parsed_args):
    git_clone(parsed_args.repo, parsed_args.branch, src_path(parsed_args),
              parsed_args.git_ssh_key)


def save_extra_requirements(parsed_args):
    """Record extra pip packages so that 'rebuild' can reinstall them."""
    path = get_path(parsed_args, "extra-requirements.txt")
    packages = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            packages = [line.strip() for line in f if line.strip()]
    for package in parsed_args.pip_package:
        if package not in packages:
            packages.append(package)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(f"{package}\n" for package in packages)
    return path, packages


def get_python(parsed_args):
    python = shutil.which(parsed_args.python)
    if not python:
        sys.exit(f"Python executable '{parsed_args.python}' not found")
    return python


def create_venv(parsed_args):
    python = get_python(parsed_args)
    path = venv_path(parsed_args)
    version = subprocess.check_output([python, "--version"], text=True).strip()
    log(f"Creating virtual environment with {version} at {path}")
    subprocess.check_call([python, "-m", "venv", path, "--prompt", NAME])
    pip_path = venv_path(parsed_args, "bin", "pip")
    subprocess.check_call([pip_path, "install", "--upgrade", "pip"])
    subprocess.check_call([pip_path, "install", "--upgrade", "setuptools"])
    requirements_path = src_path(parsed_args, "requirements.txt")
    log(f"Installing {requirements_path}")
    subprocess.check_call([pip_path, "install", "-r", requirements_path])
    extra_requirements_path, packages = save_extra_requirements(parsed_args)
    if packages:
        log(f"Installing extra packages: {' '.join(packages)}")
        subprocess.check_call([pip_path, "install", "-r",
                               extra_requirements_path])


def install_collections(parsed_args):
    if parsed_args.no_galaxy:
        return
    if not os.path.exists(src_path(parsed_args, "requirements.yml")):
        return
    log("Installing Ansible Galaxy collections")
    # --force so that version bumps in requirements.yml are picked up on
    # rebuild.
    subprocess.check_call([venv_path(parsed_args, "bin", "ansible-galaxy"),
                           "collection", "install", "--force",
                           "-p", "ansible/collections",
                           "-r", "requirements.yml"],
                          cwd=src_path(parsed_args))


def create_env_script(parsed_args):
    """Creates an environment script for the openstack-config environment."""
    env_script = get_path(parsed_args, ENV_SCRIPT)
    lines = [
        "#!/bin/bash",
    ]
    if parsed_args.vault_password_file:
        vault_password_file = os.path.abspath(parsed_args.vault_password_file)
        lines.append("export ANSIBLE_VAULT_PASSWORD_FILE="
                     f"{shlex.quote(vault_password_file)}")
    lines.append(
        f"source {shlex.quote(venv_path(parsed_args, 'bin', 'activate'))}")
    if parsed_args.openrc:
        lines.append(
            f"source {shlex.quote(os.path.abspath(parsed_args.openrc))}")
    # python-openstackclient is not in requirements.txt, so only enable
    # completion when it was installed as an extra package.
    lines.append("command -v openstack >/dev/null && "
                 "source <(openstack complete)")
    lines.append(f"cd {shlex.quote(src_path(parsed_args))}")
    content = "\n".join(lines) + "\n"

    # Write the script
    with open(env_script, "w", encoding="utf-8") as f:
        f.write(content)

    # Make the environment script executable
    os.chmod(env_script, 0o755)

    print(f"Environment script created at {env_script}")


def create(parsed_args):
    ensure_paths(parsed_args)
    clone_openstack_config(parsed_args)
    create_venv(parsed_args)
    install_collections(parsed_args)
    create_env_script(parsed_args)
    log(f"Done. Run: source {get_path(parsed_args, ENV_SCRIPT)}")


def rebuild(parsed_args):
    check_env(parsed_args)
    # Fail before removing the existing venv.
    get_python(parsed_args)
    path = venv_path(parsed_args)
    if os.path.exists(path):
        log(f"Removing {path}")
        shutil.rmtree(path)
    create_venv(parsed_args)
    install_collections(parsed_args)
    log(f"Done. Run: source {get_path(parsed_args, ENV_SCRIPT)}")


def run(parsed_args):
    check_env(parsed_args)
    env_script = get_path(parsed_args, ENV_SCRIPT)
    if not os.path.exists(env_script):
        sys.exit(f"Missing {env_script}")
    command = " ".join(shlex.quote(arg) for arg in parsed_args.command)
    cmd = f"source {shlex.quote(env_script)} && {command}"
    sys.exit(subprocess.call(cmd, shell=True, executable="/bin/bash"))


def destroy(parsed_args):
    base_path = get_path(parsed_args)
    if not os.path.exists(base_path):
        return
    check_env(parsed_args)
    if not parsed_args.yes:
        answer = input(f"Really delete '{base_path}'? [Y/N]: ")
        if answer.lower() not in ['y', 'yes']:
            return
    shutil.rmtree(base_path)


def main():
    parsed_args = parse_args()
    if parsed_args.action == "create":
        create(parsed_args)
    elif parsed_args.action == "rebuild":
        rebuild(parsed_args)
    elif parsed_args.action == "run":
        run(parsed_args)
    elif parsed_args.action == "destroy":
        destroy(parsed_args)
    else:
        raise Exception("Unknown command")


if __name__ == "__main__":
    main()
