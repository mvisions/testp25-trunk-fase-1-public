# Tutorial de instalación y prueba: TESTP25 TRUNK FASE 1

Esta guía es para testers del repositorio público [TESTP25 TRUNK FASE 1](https://github.com/mvisions/testp25-trunk-fase-1-public).
Es una compilación experimental basada en OpenDMR `v0.10.1`, no una versión oficial.

## Alcance y límites

- Seguimiento de llamadas de grupo P25 Phase I desde el canal de control.
- El seguimiento es solo de recepción: no transmite ni se afilia a la red.
- No implementa P25 Phase II.
- La función no se ha validado en un sistema P25 trunking real. Una actualización correcta del firmware no demuestra
  por sí sola que el seguimiento RF funcione.
- No se incluye una frecuencia de control ni un NAC. Deben proceder de un sistema de prueba P25 Phase I que estés
  autorizado a monitorizar. No los adivines ni uses frecuencias de servicios de emergencia.

## Requisitos

- Baofeng DM-32 o DM-32UV compatible.
- Batería cargada y cable de programación.
- OpenDMR CPS en Chrome o Edge (Web Serial). La CPS incluida es `cps/opendmr-cps.html`.
- Copia de seguridad de las dos memorias SPI de la radio: `program` y `data`. Son propias de esa unidad; no uses las
  de otro walkie. La copia del codeplug es independiente.
- Frecuencia en MHz del canal de control y NAC exacto, en hexadecimal, proporcionados por el operador de un sistema de
  prueba autorizado.

El repositorio público puede clonarse directamente.

Si solo vas a instalar y probar, descarga el [paquete precompilado](https://github.com/mvisions/testp25-trunk-fase-1-public/releases/tag/test-2026-11-28),
descomprímelo y continúa en el paso 3. No necesitas instalar el toolchain ni compilar el firmware.

## 1. Obtener el repositorio

```sh
git clone https://github.com/mvisions/testp25-trunk-fase-1-public.git
cd testp25-trunk-fase-1
```

El snapshot incluye las fuentes P25 y del vocoder en el árbol, para que el build no dependa de acceso a submódulos
privados.

## 2. Compilar el firmware

Este paso es necesario si no recibiste un paquete de prueba ya compilado. Se necesita un toolchain C-SKY Xuantie con
Newlib. El build de este snapshot se verificó con Xuantie GCC `13.0.1` experimental; no equivale al GCC `13.3.0`
indicado en las notas upstream.

```sh
make -C firmware/src CROSS=/ruta/al/bin/csky-unknown-elf- -j2
```

El archivo resultante es `firmware/src/build/opendmr.bin`. El binario no está versionado en el repositorio.

### Preparar la carpeta para el Flasher de la CPS

El Flasher necesita el firmware y dos utilidades del mismo snapshot. Desde la raíz del repositorio:

```sh
mkdir -p paquete-prueba/tools/debug/updater paquete-prueba/tools/backup/dumper
cp firmware/src/build/opendmr.bin paquete-prueba/opendmr.bin
cp firmware/tools/debug/updater/updater.bin paquete-prueba/tools/debug/updater/updater.bin
cp firmware/tools/backup/dumper/dumper.bin paquete-prueba/tools/backup/dumper/dumper.bin
cp cps/opendmr-cps.html paquete-prueba/opendmr-cps.html
```

En la CPS se selecciona la carpeta `paquete-prueba`, no el archivo `opendmr_BFUV32.bin`. Para actualizar una radio
que ya ejecuta OpenDMR, el archivo que se usa es `opendmr.bin`.

## 3. Respaldar la radio antes de escribir

1. Abre `opendmr-cps.html` del paquete descargado en Chrome o Edge; si clonaste el repositorio, abre
   `cps/opendmr-cps.html`.
2. Enciende la radio, conecta el cable, pulsa **Conectar** y elige el puerto serie del cable.
3. Pulsa **Leer de la radio** y luego **Guardar archivo** para respaldar el codeplug. Guarda el archivo en un lugar
   seguro; no lo confundas con las copias SPI.
4. En **Flasher → Copias y restaurar**, guarda las memorias `program` y `data` de esa misma radio y deja que la CPS
   termine sus comprobaciones.
5. Conserva las copias fuera del repositorio. No publiques los volcados ni el número de serie de la radio.

Si la radio tiene firmware de fábrica, no uses **Actualizar OpenDMR**. Usa **Instalar en una radio original** y sigue
las instrucciones que muestra la CPS, después de realizar y comprobar las copias.

## 4. Actualizar una radio que ya ejecuta OpenDMR

1. Mantén la radio encendida en OpenDMR y conectada por el cable. Cierra cualquier otra aplicación que esté usando el
   puerto serie.
2. En la CPS, pulsa **Conectar** y selecciona el puerto del cable.
3. Abre **Flasher**, selecciona **Actualizar OpenDMR** y, con **Cambiar…**, elige `paquete-prueba` o la carpeta
   `Actualizar DM-32` extraída del release.
4. Comprueba que la CPS encuentra `opendmr.bin` y pulsa el botón de actualización.
5. No apagues la radio ni desconectes el cable. Espera al `100 %`, al mensaje **Firmware actualizado** y al reinicio.
6. En el menú **Info Firmware** del walkie, comprueba que arranca OpenDMR y anota el commit/fecha de compilación que
   muestra. La CPS puede guardar el registro del Flasher; consérvalo si aparece un error.

La actualización desde OpenDMR escribe el firmware por el cable y reinicia la radio. No repitas el flasheo si ya
aparece **Firmware actualizado**; comprueba primero que la radio haya reiniciado.

## 5. Preparar el canal de control P25

1. Vuelve a conectar la CPS y lee el codeplug actual, o abre la copia que guardaste.
2. Crea un canal para el canal de control del sistema de prueba:
   - **Modo:** `P25`
   - **Frecuencia RX:** frecuencia exacta del canal de control, en MHz
   - **NAC:** valor exacto hexadecimal del sistema
   - **Rx Only:** activado
3. Añade el canal a una zona y selecciónalo en la radio.
4. Revisa los cambios y escribe el codeplug en la radio desde la CPS.
5. Opcional: para seguir solo el grupo seleccionado, abre el menú rápido de la radio y pon **DM Filter** en `TG`.
   El filtro compara las concesiones P25 con el TG seleccionado en el canal. Los modos `TGL` y `Ct` aún no filtran
   concesiones P25; con el filtro desactivado pueden seguirse otros grupos.

No escribas un canal con una frecuencia o NAC inventados. En la búsqueda pública realizada para Málaga, España, no
identificamos un sistema P25 Phase I de prueba; esto no descarta sistemas privados o de laboratorio. Los directorios
consultados muestran repetidores locales FM/DMR, no un sistema P25 anunciado: [RepeaterBook](https://www.repeaterbook.com/row_repeaters/Display_SS.php?state_id=ES&band=%25&freq=%25&band6=%25&loc=%25&call=%25&status_id=%25&features=%25&system=%25&coverage=%25&use)
y [HamQRG](https://hamqrg.com/repeaters/spain/malaga).

## 6. Comprobar la función

### Comprobaciones en el PC

Desde la raíz del repositorio, con Node.js 18 o posterior:

```sh
node cps/tools/web/tests/test-i18n.mjs
node cps/tools/web/tests/test-p25-control-channel.mjs
```

Para compilar y ejecutar las pruebas C del núcleo P25, con GCC disponible:

```sh
cd firmware/p25
sh c/build.sh
./bin/p25_fec_test.exe
./bin/p25_frame_test.exe
```

### Comprobación por radio

En un sistema de prueba P25 Phase I autorizado, con señal y datos correctos:

1. La radio debe permanecer en el canal de control cuando no hay una llamada de grupo activa.
2. Con **DM Filter = TG**, solo debe seguir grants del TG seleccionado; ante otros TG debe permanecer en el control.
3. Al recibir un grant del TG seleccionado, debe seguir su canal de voz y volver al control al terminar la llamada.
4. No debe afiliarse ni transmitir como parte del seguimiento trunking.

Si no hay un sistema de prueba disponible, se pueden ejecutar las pruebas de PC y confirmar que el firmware arranca,
pero no se puede afirmar que el seguimiento trunking funcione por RF. Registra el modelo, la fecha/commit del firmware,
los resultados y el log de la CPS; elimina del log o las fotos cualquier número de serie antes de compartirlos.
