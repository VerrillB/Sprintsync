"""Tests for device_status.py. The NETCONF session is mocked."""

from unittest.mock import MagicMock, patch

from sprintsync import device_status

REPLY = """
<data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces-state xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface><name>GigabitEthernet1</name><oper-status>up</oper-status></interface>
    <interface><name>GigabitEthernet2</name><oper-status>down</oper-status></interface>
    <interface><name>GigabitEthernet2.100</name><oper-status>up</oper-status></interface>
    <interface><name>Loopback100</name><oper-status>up</oper-status></interface>
  </interfaces-state>
</data>
"""


def fake_session(xml_text):
    """Return a mock that works like 'with manager.connect(...) as session'."""
    session = MagicMock()
    session.get.return_value = MagicMock(data_xml=xml_text)
    context = MagicMock()
    context.__enter__.return_value = session
    return context, session


def test_parse_interfaces_keeps_physical_gigabit_only():
    assert device_status.parse_interfaces(REPLY) == [
        ("GigabitEthernet1", "up"),
        ("GigabitEthernet2", "down"),
    ]


def test_parse_interfaces_custom_prefix():
    assert device_status.parse_interfaces(REPLY, ("Loopback",)) == [("Loopback100", "up")]


def test_parse_interfaces_empty_reply():
    assert device_status.parse_interfaces("<data/>") == []


@patch("sprintsync.device_status.manager.connect")
def test_get_interface_status_success(mock_connect):
    context, session = fake_session(REPLY)
    mock_connect.return_value = context
    result = device_status.get_interface_status("host", "830", "user", "pass")
    assert result == [("GigabitEthernet1", "up"), ("GigabitEthernet2", "down")]
    kwargs = mock_connect.call_args.kwargs
    assert kwargs["port"] == 830
    assert kwargs["look_for_keys"] is False
    assert session.get.call_args.kwargs["filter"][0] == "subtree"


@patch("sprintsync.device_status.manager.connect", side_effect=OSError("timed out"))
def test_get_interface_status_unreachable(mock_connect, capsys):
    assert device_status.get_interface_status("host", 830, "user", "pass") == []
    assert "could not read device status" in capsys.readouterr().out


def test_parse_interfaces_skips_interface_without_status():
    xml = """
<data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces-state xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface><name>GigabitEthernet1</name><oper-status>up</oper-status></interface>
    <interface><name>GigabitEthernet4</name></interface>
  </interfaces-state>
</data>
"""
    assert device_status.parse_interfaces(xml) == [("GigabitEthernet1", "up")]
