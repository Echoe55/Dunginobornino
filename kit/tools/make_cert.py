"""Make the HTTPS certificate the local server answers with.

    python kit/tools/make_cert.py

Covers kit/config/project.json "redirect_hosts" and nothing else: the certificate authority it makes is itself limited to those names, so trusting
it cannot be used to impersonate any other site. Run it again after changing the list, and then  kit/tools/redirect.py apply  again.
Everything is written to local/certs/, which is never committed.
"""
import datetime
import ipaddress
import os
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

import project
from platforms import current

CERTS = os.path.join(project.ROOT, 'local', 'certs')
CA_DAYS, SERVER_DAYS = 3650, 825        # 825 days is the longest many clients accept
KEY_BITS = 2048


def new_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=KEY_BITS)


def name(text):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])


def start(subject, issuer, key, days):
    now = datetime.datetime.now(datetime.timezone.utc)
    return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=days)))


def make_ca(hosts):
    key = new_key()
    limits = x509.NameConstraints([x509.DNSName(h) for h in hosts] + [x509.IPAddress(ipaddress.ip_network('127.0.0.1/32'))], None)
    usage = x509.KeyUsage(digital_signature=False, content_commitment=False, key_encipherment=False, data_encipherment=False, key_agreement=False,
                          key_cert_sign=True, crl_sign=True, encipher_only=False, decipher_only=False)
    subject = name(f'custom-server local CA ({project.identity()})')
    cert = (start(subject, subject, key, CA_DAYS).add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(usage, critical=True).add_extension(limits, critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False).sign(key, hashes.SHA256()))
    return key, cert


def make_server(hosts, ca_key, ca_cert):
    key = new_key()
    names = x509.SubjectAlternativeName([x509.DNSName(h) for h in hosts] + [x509.IPAddress(ipaddress.ip_address('127.0.0.1'))])
    cert = (start(name('custom-server'), ca_cert.subject, key, SERVER_DAYS).add_extension(names, critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False).sign(ca_key, hashes.SHA256()))
    return key, cert


def write(file, *parts):
    with open(os.path.join(CERTS, file), 'wb') as f:
        f.write(b''.join(parts))


def pem(thing):
    if isinstance(thing, x509.Certificate):
        return thing.public_bytes(serialization.Encoding.PEM)
    return thing.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


def main():
    hosts = project.load().get('redirect_hosts') or []
    if not hosts:
        sys.exit('kit/config/project.json "redirect_hosts" is empty: list the game\'s server names there first')
    os.makedirs(CERTS, exist_ok=True)
    ca_key, ca_cert = make_ca(hosts)                # the CA's key is thrown away: nothing more can ever be signed with it
    key, cert = make_server(hosts, ca_key, ca_cert)
    write('ca.pem', pem(ca_cert))
    write('server.pem', pem(cert), pem(ca_cert))
    write('server.key', pem(key))
    print(f"wrote local/certs for {', '.join(hosts)}\nnext, {current.ELEVATED}: python kit/tools/redirect.py apply")


if __name__ == '__main__':
    main()
