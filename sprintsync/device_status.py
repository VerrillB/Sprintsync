"""Read interface status from a Cisco IOS XE device over NETCONF.

Owner: Abraham Y. Ileto
Branch: feature/device-status

Uses the ietf-interfaces YANG model (RFC 8343) over NETCONF (port 830).
"""

import xml.etree.ElementTree as ET

from ncclient import manager

TIMEOUT = 20
INTERFACE_PREFIXES = ("GigabitEthernet",)

STATE_FILTER = """
<interfaces-state xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
  <interface>
    <name/>
    <oper-status/>
  </interface>
</interfaces-state>
"""


def parse_interfaces(xml_text, prefixes=INTERFACE_PREFIXES):
    """Return (name, oper-status) pairs from a NETCONF reply.

    Only physical interfaces whose names start with one of the prefixes are kept.
    Subinterfaces such as GigabitEthernet2.100 are skipped.
    """
    root = ET.fromstring(xml_text)
    results = []
    for interface in root.iterfind(".//{*}interface"):
        name = interface.findtext("{*}name")
        status = interface.findtext("{*}oper-status")
        if name and status and name.startswith(prefixes) and "." not in name:
            results.append((name, status))
    return results


def get_interface_status(host, port, username, password):
    """Return a list of (interface name, oper-status) tuples.

    Return an empty list if the device cannot be reached or rejects the login,
    so the stand-up still posts, with 'Device unreachable'.
    """
    try:
        with manager.connect(
            host=host,
            port=int(port),
            username=username,
            password=password,
            hostkey_verify=False,
            allow_agent=False,
            look_for_keys=False,
            timeout=TIMEOUT,
        ) as session:
            reply = session.get(filter=("subtree", STATE_FILTER))
            return parse_interfaces(reply.data_xml)
    except Exception as error:  # noqa: BLE001 - any NETCONF failure means unreachable
        print(f"Warning: could not read device status. {error}")
        return []
