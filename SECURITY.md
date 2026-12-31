# Security

If you find a security problem (for example, a way for a bot's Klang token to leak, or for a
request to reach Discord despite the firewall), please **don't open a public issue**. Report it
privately from the repository's **Security** tab, with **Report a vulnerability**.

Only the latest release is supported.

If a scanner reports setuptools 70.3.0 in the image, it's a false positive: pip lists it in its
inventory but includes only a part without the vulnerable code. It's declared in
[`.vex/red-klang.openvex.json`](.vex/red-klang.openvex.json), which Trivy accepts with `--vex`.

---

**Español:** si encuentras un fallo de seguridad (por ejemplo, una forma de que se filtre el token
de Klang de un bot, o de que una petición llegue a Discord pese al cortafuegos), **no abras un issue
público**: avísalo en privado desde la pestaña **Security** del repositorio, con **Report a
vulnerability**. Solo se da soporte a la última versión.

Si un escáner avisa de setuptools 70.3.0 en la imagen, es un falso positivo: pip lo pone en su
inventario, pero solo incluye una parte sin el código vulnerable. Está declarado en
[`.vex/red-klang.openvex.json`](.vex/red-klang.openvex.json), que Trivy acepta con `--vex`.
