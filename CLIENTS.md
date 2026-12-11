# OpenStack client plugins

`python-openstackclient` (10.7.0) includes these services; no extra packages
are needed for them:

| Service        | Commands                                      |
|----------------|-----------------------------------------------|
| Nova           | `server`, `flavor`, `aggregate`, `keypair`    |
| Keystone       | `project`, `user`, `role`, `domain`           |
| Glance         | `image`                                       |
| Neutron (core) | `network`, `subnet`, `router`, `port`         |
| Cinder         | `volume`                                      |
| Swift          | `container`, `object`                         |
| Placement      | `resource provider`, `allocation candidate`   |
| Manila         | `share`                                       |
| Cyborg         | `accelerator`                                 |

Other services need their own plugin, installed alongside it:

| Service        | Package                    | Commands                     |
|----------------|----------------------------|------------------------------|
| CloudKitty †   | `python-cloudkittyclient`  | `rating`                     |
| Magnum †       | `python-magnumclient`      | `coe`                        |
| Octavia        | `python-octaviaclient`     | `loadbalancer`               |
| Designate      | `python-designateclient`   | `zone`, `recordset`          |
| Heat           | `python-heatclient`        | `stack`                      |
| Barbican       | `python-barbicanclient`    | `secret`                     |
| Ironic         | `python-ironicclient`      | `baremetal`                  |
| Aodh           | `aodhclient`               | `alarm`                      |
| Gnocchi        | `gnocchiclient`            | `metric`                     |
| Blazar         | `python-blazarclient`      | `reservation`                |
| Masakari       | `python-masakariclient`    | `segment`                    |
| Trove          | `python-troveclient`       | `database`                   |
| Neutron extras | `python-neutronclient`     | `bgp`, `firewall`, `vpn`     |

† The openstack-config playbooks install these, along with `openstacksdk`
and `python-openstackclient`, into their own `openstack-config-venv`. Add
them as extra packages only to use the commands interactively.

## Adding plugins

Pass them when creating or rebuilding an environment:

```console
$ ./beokay-openstack.py rebuild --base-path ~/envs/acme \
    --pip-package python-octaviaclient \
    --pip-package python-designateclient
```

Or list them in `<base-path>/extra-requirements.txt` and run `rebuild`:

```
python-openstackclient
python-cloudkittyclient
python-octaviaclient
python-designateclient
```
