* **[Engine]** Python 3.14, Qt 6.12 and the other library versions from upstream v1.6.0. The map draws through OpenGL, as upstream's does (#1031); set `QSG_RHI_BACKEND=d3d11` to go back.
* **[Engine]** Saving works on Python 3.14. The squadron generator kept a counter that Python 3.14 cannot save, which makes every save fail in upstream v1.6.0's source. Older saves still load.
