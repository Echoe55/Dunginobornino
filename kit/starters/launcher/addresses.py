"""What addresses does this computer have, and could a friend reach them?

Only a real connection from the friend's computer proves anything. This is for choosing what to put in a join code, and for telling a host
honestly when it is unlikely to work.
"""
import ipaddress
import re
import socket

HOME, VPN, SHARED, INTERNET, USELESS = 'home network', 'vpn', 'shared by the provider', 'internet', 'useless'
WHO_CAN_REACH = {
    HOME: 'People in the same home can join.',
    VPN: 'Friends on the same VPN can join.',
    SHARED: 'Your internet provider shares this address among customers, so friends cannot reach it. A VPN such as Tailscale will work.',
    INTERNET: 'Friends can probably join over the internet.',
}
PROVIDER_SHARED = ipaddress.ip_network('100.64.0.0/10')     # for CGNAT; some VPNs use it too, so the adapter's name decides
VPN_ADAPTER = re.compile(r'tailscale|zerotier|radmin|hamachi|wireguard|openvpn|^(tun|tap|utun|wg|zt)\d*', re.I)
PRETEND_ADAPTER = re.compile(r'vethernet|virtualbox|vmware|docker|wsl|^(br-|veth|virbr|vmnet)', re.I)


def kind(address, adapter=''):
    """How an address can be reached, given the network adapter it belongs to."""
    ip = ipaddress.ip_address(address.split('%')[0])
    if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified or PRETEND_ADAPTER.search(adapter):
        return USELESS
    if VPN_ADAPTER.search(adapter):
        return VPN
    if ip.version == 4 and ip in PROVIDER_SHARED:
        return SHARED
    return HOME if ip.is_private else INTERNET


def mine():
    """[(address, kind)] of this computer, most useful first."""
    import psutil
    families = (socket.AF_INET, socket.AF_INET6)
    found = [(a.address.split('%')[0], kind(a.address, adapter)) for adapter, addresses in psutil.net_if_addrs().items()
             for a in addresses if a.family in families]
    order = [INTERNET, VPN, HOME]
    return sorted((f for f in found if f[1] in order), key=lambda f: order.index(f[1]))


def advice(kinds):
    """What to tell a host, in plain words."""
    best = next((k for k in (INTERNET, VPN, SHARED, HOME) if k in kinds), None)
    return WHO_CAN_REACH.get(best, 'This computer does not seem to be connected to a network.')
