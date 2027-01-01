# Xtreme360 Test Kit

Tries [Xtreme360](https://github.com/Open-Xtreme-360/open-xtreme360) on a real Xbox 360, with free games only, and says whether it's
within the [performance limits](https://github.com/Open-Xtreme-360/open-xtreme360/blob/main/docs/performance.md).

*Testa o Xtreme360 em um Xbox 360 de verdade, só com jogos livres, e diz se ele está dentro dos limites de desempenho.*

1. Install test builds of the launcher and of the emulators (`DEV=ON tools/build.sh`, in each), turn the emulators on in the
   Plug-ins tab, and FTP in Settings.
2. On the PC, with Python 3.10 or later:

   ```bash
   python3 testkit.py all <console's address>
   ```

   It takes about seven minutes. Leave the controller alone meanwhile.

| | |
|---|---|
| `get` | Only downloads the games, to `games/` |
| `send` | Sends them to the console |
| `launcher` | Goes through the tabs |
| `games --only SNES` | Plays some of them |

The games come straight from who made them, and are checked. They aren't in this repository:

| Game | System | License |
|---|---|---|
| [Nova the Squirrel](https://github.com/NovaSquirrel/NovaTheSquirrel) | NES | GPL-3.0 |
| [µCity](https://github.com/AntonioND/ucity) | Game Boy Color | GPL-3.0 |
| [240p Test Mini](https://github.com/pinobatch/240p-test-mini) | Game Boy Advance | GPL-2.0 |
| [SNES Speed Test](https://github.com/VitorVilela7/SnesSpeedTest) | SNES | None stated, offered by its author |
| [Miniplanets](https://github.com/sikthehedgehog/miniplanets) | Mega Drive | Zlib |
| [He Run](https://github.com/emymin/He-Run-PSX) | PS1 | None stated, offered by its author |

**Add a game:** a line in `games.json`, if its author offers it for free. Commercial games aren't accepted, not even old ones.

Tests: `python3 tests/test_testkit.py` · GPL-3.0 or later

An independent project, not affiliated with the console's maker. Trademarks belong to their owners. / Projeto independente, sem vínculo com a fabricante do console. As marcas são dos seus donos. [Terms and privacy](https://open-xtreme-360.github.io/open-xtreme360/legal/) / [Termos e privacidade](https://open-xtreme-360.github.io/open-xtreme360/legal/)
