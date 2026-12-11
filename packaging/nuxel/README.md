# Native package manifest template (NOT signed or store ready)

Based on the recoverable Nuxel `docs/app-store.md` manifest example. This is
not an installable `.nuxel` package. Validate actual permissions with the
current Nuxtore policy and add the necessary approved selected-file, audio
socket and MPRIS name ownership permissions. No new device capabilities,
network permissions or direct modem control are requested by this draft.
If optional call watching is enabled, grant only the verified read-only
service access under the real Nuxel security policy. Do not bypass policy.

The RPM is the supported development delivery format. Use the registration
helper separately after installing. Official `.nuxel` package creation,
signature and repository publication require the owner's signing key and
current store validator; none are included or impersonated.

## v0.3.2 Nuxel RPM

`packaging/nuxel/nuxel-amp.spec` builds the Nuxel mobile Fedora OS variant
(`nuxel-amp-nuxel`) for aarch64. The published release artifact filename is
`nuxel-amp-v0.3.2-nuxel-aarch64.rpm`. It installs the player plus the optional
lock-screen companion files and the launcher registry helper. The desktop
`packaging/nuxel-amp.spec` intentionally excludes those Nuxel-only files.
