# Packstone

An environment management tool for
[openstack-config](https://github.com/stackhpc/openstack-config), inspired by
[Beokay](https://github.com/stackhpc/beokay).

An openstack-config environment is comprised of a few parts:

* A checkout of an openstack-config repository, typically a customer's copy
  of the template
* A Python virtual environment with the repository's `requirements.txt` and
  any extra packages, such as `python-cloudkittyclient`
* A set of Ansible collections, installed from
  [Ansible Galaxy](https://galaxy.ansible.com)

Python upgrades and requirement bumps mean these environments regularly need
remaking. `packstone.py` creates them in one command and rebuilds the
virtual environment without touching the checkout.

## Usage

`packstone.py` has no dependencies outside of the Python standard
library. It supports four subcommands:

| Subcommand | Description |
|---|---|
| `create` | Create an openstack-config environment |
| `rebuild` | Recreate the virtual environment of an existing environment |
| `run` | Run a command in an openstack-config environment |
| `destroy` | Destroy an openstack-config environment |

The command provides help at the global level (`packstone.py -h`), and
for each subcommand (`packstone.py <command> -h`).

### Layout

```
<base-path>/
├── openstack-config.sh       # source this to use the environment
├── extra-requirements.txt    # extra pip packages
├── src/openstack-config/     # repository checkout
└── venvs/openstack-config/   # Python virtual environment
```

### Examples

Create an environment:

```console
$ ./packstone.py create \
    --base-path ~/envs/acme \
    --repo git@github.com:stackhpc/acme-openstack-config.git \
    --branch main \
    --pip-package python-openstackclient \
    --pip-package python-cloudkittyclient \
    --vault-password-file ~/vault-pass \
    --openrc ~/acme-openrc.sh
```

Use it:

```console
$ source ~/envs/acme/openstack-config.sh
$ tools/openstack-config -e prod
```

Or run a single command without sourcing:

```console
$ ./packstone.py run --base-path ~/envs/acme -- \
    tools/openstack-config -e prod
```

Rebuild the virtual environment, for example after a Python upgrade:

```console
$ ./packstone.py rebuild --base-path ~/envs/acme --python python3.12
```

Destroy the environment:

```console
$ ./packstone.py destroy --base-path ~/envs/acme
```

### Extra pip packages

`extra-requirements.txt` is a standard pip requirements file. Packages given
with `--pip-package` are added to it, and `rebuild` installs it after
`requirements.txt`. Edit it to pin, add or remove packages, then run
`rebuild`:

```
python-openstackclient
python-cloudkittyclient==5.0.0
```

To change a pinned version, edit the existing line rather than passing
`--pip-package` again, otherwise both versions are listed and pip will fail.

See [CLIENTS.md](CLIENTS.md) for which OpenStack services need an extra client
package, and which are installed automatically by the openstack-config
playbooks.

### Environment script

`openstack-config.sh` activates the virtual environment, enables `openstack`
command completion if `python-openstackclient` is installed, and changes to
the repository checkout. If given at creation time, it also exports
`ANSIBLE_VAULT_PASSWORD_FILE` and sources the openrc file.
