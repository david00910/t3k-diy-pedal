# Daisy NAM-pedál v1.1 – teljes specifikáció (Claude Code)

> Javasolt hely a repóban: `docs/SPEC.md`.
>
> Ez a dokumentum az egyetlen forrás a projekt hardver- és firmware-változtatásaihoz. Claude Code ebből dolgozik: a referenciatervet (TONE3000 × Daisy DIY pedál) ennek alapján kell módosítani KiCad 10-ben, ellenőrizni (ERC, netlista-összevetés, DRC), és a firmware egyetlen konstansát átírni.
>
> Állapot: **v1.1, szimulációval ellenőrizve, még nincs megépítve.** Dátum: 2026-12-15.
> Vizuális kapcsolási rajz (ember számára): https://claude.ai/artifact/ErkLDmJ6SSPqFAoCLoPqPW
>
> **Errata (2026-12-15, a KiCad-munka előtti átnézés alapján):**
> 1. A referenciában C1 a jacknél van (`IN` – `GND`, C2 előtt), nem R1 után. A v1.1 áthelyezi `U1A_INP`-re: ez új, 10. változtatás, a BOM-ban „módosult (bekötés)”.
> 2. C9 a referenciában a +5V-on volt, most `VCC`-n van: BOM-állapota „módosult (bekötés)”.
> 3. A. függelék `values`: A1, C3, C10, C11 kikerült, mert a referencia értékmezőit (`Electrosmith_Daisy_Seed_Rev4`, `100u`) nem írjuk át. Ami nincs a `values`-ban, annak az értéke a referencia-netlistával egyezzen. JP1 értéke `Jumper_2_Open` (`Jumper:Jumper_2_Open` szimbólum), C14 értéke `1n5`, a DNP a KiCad DNP-attribútuma.
> 4. `kInputLevelDbu` ideiglenes értéke 8,4 helyett **9,1**: a TAC5242 egyvégű bemenete kb. 5 kΩ, ezzel a PAD −6,9 dB.
> 5. A puffer és a konverter vágása közti tartalék csak kb. 1 dB (12. fejezet, 7. pont).
> 6. A referencia-netlista a repóban: `tools/ref-4ab84df.net`. A B. függelék `run.py`-ja a `models.inc`-et a saját mappájából olvassa.

---

## 0. Feladat röviden (Claude Code számára)

1. Forkold vagy klónozd a referencia repót (`tone-3000/t3k-diy-pedal`, rögzített commit: `4ab84dfea8fbb4399c83f6ecb81f89c542e2fb91`), és dolgozz egy külön ágon (javasolt: `v1.1-analog`).
2. Módosítsd a `hardware/pcb/nam-pedal-diy.kicad_sch` fájlt a 4–5. fejezet szerint.
3. Futtasd az ERC-t (`kicad-cli sch erc`), exportáld a netlistát, és **automatikusan** vesd össze az A. függelék gépi olvasható netlistájával. Az elfogadás feltételei a 10. fejezetben vannak.
4. Frissítsd a BOM-ot (`bom.csv` és `bom-kicad.csv`), exportáld a `schematic.pdf`-et.
5. Írd át a firmware-ben a `kInputLevelDbu` konstanst és a hozzá tartozó magyarázó kommentet (8. fejezet).
6. A NYÁK-ot ne huzalozd automatikusan. A felhasználó (Dávid) a KiCad GUI-ban frissíti a NYÁK-ot a kapcsolásból (F8), te pedig a 9. fejezet szerint átnézed, futtatod a DRC-t, és Gerbert exportálsz.
7. Minden lépés kerüljön commitba, a végén nyiss PR-t. A felhasználó GitHub PR-okon, review-ügynökökkel dolgozik.

**Nem cél ebben a körben:** új effektek (zengető, delay) a firmware-ben, sztereó kimenet, egyedi doboz vagy NYÁK-forma. Ezek külön specifikációt kapnak (lásd 12. fejezet).

---

## 1. Háttér és döntési napló

- **A cél:** egy régi Laney Prism P65 gitárkombó (65 W RMS, 12"-es Celestion, DSP-s előfok) hangjának megújítása. A gyári DSP-előfok gyenge, a hangszóró, a doboz és a végfok marad.
- **Elvetett utak:**
  - Csöves hibrid előfok (JCM800 2203, 12AX7, nagyfeszültségű táp): drágább (kb. 180–230 €), hetekig tartó munka.
  - Analóg tranzisztoros amp-in-a-box (SansAmp-klón, Runoffgroove): olcsó, de csak egyféle karakter.
  - Kész modellező pedál (Tonex One, Zoom Neurig): működne, de nem barkácsprojekt.
- **A választott út:** Daisy Seed3 alapú NAM (Neural Amp Modeler, A2-Lite) capture-lejátszó pedál a TONE3000 nyílt forrású (MIT) DIY tervéből. A pedál a Laney végfokára dolgozik, egy új végfok-bemeneti jacken keresztül.
- **A felhasználó döntései:**
  - Saját NYÁK és saját doboz, nem a Tayda-kit.
  - Előbb breadboard, utána NYÁK.
  - A KiCad-munkát Claude Code végzi a felhasználó gépén (KiCad 10).
  - A Seed3-at EU-ból rendeli elő, a szállítás december közepére várható.
- **A végfok marad.** Tiszta, és 65 W egy 12"-esre bőven elég. Új végfok csak sztereóhoz vagy hiba esetén kellene.

---

## 2. Rendszer-áttekintés

```
Gitár ─► [Pedál: bemeneti puffer ─► PAD ─► Seed3 ADC ─► NAM A2-Lite (+ opc. 2. blokk) ─► EQ ─► Seed3 DAC ─► kimeneti puffer]
      ─► Laney P65: új végfok-bemeneti kapcsolós jack ─► meglévő végfok (valószínűleg TDA7294-es típus, NEM ellenőrizve) ─► Celestion 12"
         (a gyári DSP-panel jele a kapcsolós jacken keresztül kiiktatódik, ha dugó van benne)
```

- A pedál firmware-e (TONE3000): minden presetben egy vagy két blokk. Az 1. blokk A2-Lite NAM capture, a 2. blokk egy újabb capture vagy egy hangfal-IR. A jelút: zajzár → bemeneti szint → NAM → 2. blokk → 3 sávos EQ → kimeneti szint. 4 preset forgókapcsolóval. Bypass: digitális átvezetés.
- **Valódi hangszóróval nincs hangfal-IR.** A 2. blokkba csak capture kerülhet (pl. egy overdrive-pedál capture-je, utána az erősítőé). Csak erősítős (DI) capture-t szabad használni, „full rig” capture-t nem.
- **A Laney végfok becsült érzékenysége:** teljes kivezérléshez 0,5–0,7 Vrms (TDA7294 adatlap szerinti 30 dB-es erősítéssel, 4–8 Ω-os terhelésen számolva). A bemeneti impedancia becslése kb. 22 kΩ. **Mindkettő mérendő.** A Seed3 0 dBFS-nél 1,0 Vrms-et ad ki, így a pedál OUTPUT gombja Masterként működik. A végfok soha ne vágjon.

---

## 3. A referenciaterv

- Repó: https://github.com/tone-3000/t3k-diy-pedal (MIT). A hardver a `hardware/pcb/` mappában van: KiCad 10 projekt (`nam-pedal-diy.kicad_pro/.kicad_sch/.kicad_pcb`), saját könyvtár (`prj_lib.kicad_sym`, `prj_lib.pretty/`), 4 rétegű, 1,6 mm-es, csak furatszerelt NYÁK.
- A firmware a `t3k_pedal.cpp` és a `t3k_pedal.h` fájlokban van. Az A2-Lite motor a `nam-a2-engine/` almodulban, a konvolúció a `daisyConvol/`-ban.
- **A referencia analóg része, és amit kifogásolunk benne:**
  - **Bemenet:** `IN → (C1 100p a földre) → C2 1µ → R1 1k → R2/R3 1M–1M osztó +5V-ról (2,5 V) → U1A TL072 követő → RV7 10k trimmer → Seed3 AUDIO_IN_1 (16. láb)`.
    - A bemeneti impedancia ≈ 500 kΩ (R2∥R3).
    - A TL072 +5 V-ról megy, és a firmware saját kommentje szerint kb. ±1 V csúcsnál (≈ −1 dBu) vág, 3 dB-lel a konverter végkitérése alatt.
    - A klasszikus TL072 közös módusú bemenete csak a negatív sín +4 V-tól garantált, ezért 5 V-os tápon a specifikáción kívül működik.
  - **Kimenet:** `Seed3 AUDIO_OUT_1 (18) → C4 1µ → R5/R6 1M–1M osztó +5V-ról → U1B követő → R7 100R → C5 1µ → (R8 100k a földre) → OUT`.
  - **Táp:** `J8 → D1 1N5817 → VCC → (C3 100µ, C6 100n, C7 100n) → U2 78L05 → +5V (C8, C9 100n)`. A Seed3 tápja: `VCC → R4 3R3 → C10 100µ → R9 3R3 → C11 100µ → DSY_VIN (39. láb)`.
- **Kalibráció a firmware-ben (`t3k_pedal.h`):** `kInputLevelDbu = 2.2f`, `kOutputLevelDbu = 2.2f`. A Seed3 kodekje TAC5242, aszimmetrikus bemenetű, AC-csatolt, a végkitérés 1,0 Vrms, ami +2,2 dBu. A firmware ebből számolja a capture-ök bemeneti erősítését (`gain = kInputLevelDbu − capture input_level_dbu`). A clippinget 0,98-as kivezérlésnél jelzi a státusz LED-en.

---

## 4. Változtatások a v1.1-ben (indoklással)

| # | Változtatás | Miért |
|---|---|---|
| 1 | U1: TL072 → **TLC2272** (DIP-8, azonos lábkiosztás) | Sínig vezérelhető kimenet, a bemeneti közös módusú tartomány a negatív sínt is tartalmazza (VSS − 0,3 V … VDD − 1 V min.), 9 nV/√Hz, 1 pA bias. Tápfeszültség: 4,4–16 V. |
| 2 | U1 tápja: +5 V → **VCC (≈ 8,7 V)** | Nagyobb kivezérlési tartalék. |
| 3 | Munkapont: R2/R3 és R5/R6 osztók → külön **VREF ≈ 3,95 V** (R19 120k / R20 100k, C15 47µ + C16 100n), R2 = R5 = 1M a VREF-re | 1 MΩ-os bemeneti impedancia (500 kΩ helyett). A VREF szándékosan nem VCC/2: a TLC2272 bemenete felfelé csak VDD − 1 V-ig megy, ezért a középpont lejjebb kerül, és a kivezérlés szimmetrikus. |
| 4 | RV7 trimmer → **C12 10µ + fix PAD (R16 1k soros, R17 1k + JP1 a földre) + R21 100k** | Ismert, rögzített csillapítás, ezért a `kInputLevelDbu` determinisztikus. JP1 zárva: −6,2…−6,9 dB. JP1 nyitva: −0,4…−1,7 dB. |
| 5 | U2 (78L05), C7, C8 és a +5V háló **törölve** | Már nem kell. |
| 6 | C2: 1µ → **100n** fólia | 1 MΩ mellett 1,6 Hz-es alsó határfrekvencia, gyorsabb beállás bekapcsoláskor. |
| 7 | C5: 1µ → **2µ2** fólia | A Laney végfok bemeneti impedanciája ismeretlen. 22k-val számolva 20 Hz-en is csak −0,2 dB. |
| 8 | **Új, opcionális:** R18 3k3 soros + C14 1n5 a földre a Seed3 kimenete után (DNP) | Aluláteresztő kb. 32 kHz-en a DAC magas frekvenciás zaja ellen, ha szükség lenne rá. Ha nincs beültetve, R18 helyére 0 Ω vagy átkötés kerül, C14 üres marad. |
| 9 | Minden más (kezelőszervek, LED-ek, jackek, DC aljzat, Seed3 lábkiosztás) **változatlan** | Firmware-kompatibilitás. |
| 10 | C1 100p: `IN` (C2 előtt) → **`U1A_INP` – `GND`** (R1 után) | R1-gyel 1,6 MHz-es RF-aluláteresztőt alkot (7. fejezet). *(Errata.)* |

---

## 5. Teljes kapcsolás (alkatrész–háló leírás)

Hálónevek: a meglévő címkéket (`IN`, `IN_DSY`, `OUT_DSY`, `OUT`, `DSY_VIN`, `VCC`, `GND`, `+3.3VA`, `INPUT_VOL`, `OUTPUT_VOL`, `BASS`, `MID`, `TREBLE`, `NOISE_GATE`, `FTSW`, `ROTARY1..4`, `LED1..5`) tartsd meg. Új címke: **`VREF`**. A belső hálók (`N_*`, `U1A_*`, `U1B_*`, `DC_IN_P`, `DSY_VIN_F`) KiCad-ben lehetnek automatikus nevűek, az összevetés kapcsolódás alapján történik (lásd A. függelék).

### 5.1 Táp
| Ref | Érték | Bekötés |
|---|---|---|
| J8 | DC aljzat 2,1 mm, kapcsolós | változatlan: 1 → GND (középen negatív), 2 → `DC_IN_P`, 3 → nincs bekötve |
| D1 | 1N5817 | A (2. láb) → `DC_IN_P`, K (1. láb) → `VCC` |
| C3 | 100µ / 25V elko | + → `VCC`, − → `GND` |
| C6 | 100n fólia | `VCC` – `GND` |
| R4 | 3R3 | `VCC` – `DSY_VIN_F` |
| C10 | 100µ / 25V elko | + → `DSY_VIN_F`, − → `GND` |
| R9 | 3R3 | `DSY_VIN_F` – `DSY_VIN` |
| C11 | 100µ / 25V elko | + → `DSY_VIN`, − → `GND` |
| R19 | 120k | `VCC` – `VREF` |
| R20 | 100k | `VREF` – `GND` |
| C15 | 47µ / 25V elko | + → `VREF`, − → `GND` |
| C16 | 100n | `VREF` – `GND` |
| C9 | 100n fólia | `VCC` – `GND`, **az U1 8. lábához a lehető legközelebb** |

### 5.2 Bemenet (U1A)
| Ref | Érték | Bekötés |
|---|---|---|
| J2 | 6,3 mm jack | változatlan: T → `IN`, TN → R15 → `GND`, S → `GND` |
| R15 | 10k | változatlan: J2.TN – `GND` |
| C2 | 100n fólia | `IN` – `N_C2` |
| R1 | 1k | `N_C2` – `U1A_INP` |
| C1 | 100p kerámia (C0G) | `U1A_INP` – `GND` |
| R2 | 1M | `U1A_INP` – `VREF` |
| U1 (A egység) | TLC2272 | 3 (+) → `U1A_INP`, 2 (−) → `U1A_OUT`, 1 (kimenet) → `U1A_OUT` |
| C12 | 10µ / 25V elko | + → `U1A_OUT`, − → `N_PAD` |
| R16 | 1k | `N_PAD` – `IN_DSY` |
| R17 | 1k | `IN_DSY` – `N_JP` |
| JP1 | 2 tűs tüskesor + jumper | `N_JP` – `GND` (zárva: PAD be) |
| R21 | 100k | `IN_DSY` – `GND` |
| A1 | Daisy Seed3 | 16 (AUDIO_IN_1) → `IN_DSY` |

### 5.3 Kimenet (U1B)
| Ref | Érték | Bekötés |
|---|---|---|
| A1 | Daisy Seed3 | 18 (AUDIO_OUT_1) → `OUT_DSY` |
| R18 | 3k3 (opcionális) vagy 0 Ω | `OUT_DSY` – `N_R18` |
| C14 | 1n5 fólia/C0G, **DNP** | `N_R18` – `GND` |
| C4 | 1µ fólia | `N_R18` – `U1B_INP` |
| R5 | 1M | `U1B_INP` – `VREF` |
| U1 (B egység) | TLC2272 | 5 (+) → `U1B_INP`, 6 (−) → `U1B_OUT`, 7 (kimenet) → `U1B_OUT` |
| U1 (táp egység) | TLC2272 | 8 → `VCC`, 4 → `GND` |
| R7 | 100R | `U1B_OUT` – `N_R7` |
| C5 | 2µ2 fólia | `N_R7` – `OUT` |
| R8 | 100k | `OUT` – `GND` |
| J3 | 6,3 mm jack | változatlan: T → `OUT`, S → `GND` |

### 5.4 Seed3 bekötés (változatlan, a firmware-rel egyeztetve)
A számok a Seed3 40 tűs fejlécének fizikai lábszámai. A firmware logikai számozása: 1–15. láb = D0–D14 (láb = D + 1), 22–37. láb = D15–D30 (láb = D + 7).

| Seed3 láb | Háló | Bekötés |
|---|---|---|
| 16 | `IN_DSY` | 5.2 |
| 18 | `OUT_DSY` | 5.3 |
| 20 (AGND), 40 (DGND) | `GND` | |
| 21 (3V3_A) | `+3.3VA` | RV1–RV6 1-es lába |
| 22–27 (ADC_0–5) | `INPUT_VOL`, `OUTPUT_VOL`, `BASS`, `MID`, `TREBLE`, `NOISE_GATE` | RV1–RV6 csúszkája (2-es láb), 3-as láb → `GND`, mind B10k lineáris |
| 2, 3, 4, 5 | `ROTARY4`, `ROTARY3`, `ROTARY2`, `ROTARY1` | SW1 (1×4 forgókapcsoló) 4/3/2/1 lába, a közös pont (5/MP) → `GND`. A firmware tükrözve olvassa: az 1. fizikai állás az 1. preset. **Ne változtasd.** |
| 30 (D23) | `FTSW` | SW2 (nyomógombos SPDT) C → `FTSW`, B → `GND`, A nincs bekötve. Belső felhúzás. |
| 31, 32, 33, 34 | `LED1`…`LED4` | → R10…R13 (2k) → D2…D5 → `GND` (preset LED-ek) |
| 35 | `LED5` | → R14 (2k) → D6 → `GND` (státusz LED: aktív/bypass, clippingnél villog) |
| 38 (3V3_D) | `+3.3V` | nincs használva (mint a referenciában) |
| 39 (VIN) | `DSY_VIN` | 5.1 |

### 5.5 Törlendő a referenciából
`R3`, `R6`, `RV7`, `U2` (78L05), `C7`, `C8`, a `+5V` tápszimbólumok és a `+5V` háló. Az összevetés után a `+5V` nevű háló nem létezhet.

---

## 6. Alkatrészlista (BOM)

Footprintek: ahol nincs más megadva, a referencia footprintjei. Ellenállás: `Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal`. Fóliakondenzátor: `Capacitor_THT:C_Rect_L7.2mm_W2.5mm_P5.00mm`. Elko: `Capacitor_THT:CP_Radial_D5.0mm_P2.00mm`. Op-amp: `PDIP8` + aljzat.

| Jelölés | Érték | Footprint / megjegyzés | Állapot |
|---|---|---|---|
| A1 | Daisy Seed3 | `Module:Electrosmith_Daisy_Seed`, 2 × 20 tűs magas hüvelysor | változatlan |
| U1 | **TLC2272** (TLC2272ACP vagy CP, DIP-8) | PDIP8 + precíziós aljzat | módosult |
| D1 | 1N5817 | DO-41 | változatlan |
| C1 | 100p C0G kerámia | `C_Disc_D3.0mm_W1.6mm_P2.50mm` | módosult (bekötés) |
| C2 | **100n** fólia 63V | C_Rect P5 | módosult |
| C3, C10, C11 | 100µ / 25V elko | CP_Radial | változatlan |
| C4 | 1µ fólia 63V | C_Rect P5 | változatlan |
| C5 | **2µ2** fólia 63V | C_Rect P5, **a beszerzett alkatrész szélessége szerint** (gyakran W3.5–4.5 mm) | módosult |
| C6 | 100n fólia | C_Rect P5 | változatlan |
| C9 | 100n fólia | C_Rect P5; most `VCC` – `GND`, az U1 8. lábánál | módosult (bekötés) |
| C12 | **10µ / 25V elko** | CP_Radial; + az U1A felé | új |
| C14 | **1n5** fólia vagy C0G | C_Rect P5, **DNP** | új |
| C15 | **47µ / 25V elko** | CP_Radial | új |
| C16 | **100n** | C_Rect P5 | új |
| R1 | 1k | | változatlan |
| R2, R5 | 1M | most a `VREF`-re csatlakoznak | módosult (bekötés) |
| R4, R9 | 3R3 | ≈ 75 mW 150 mA-en, a 1/4 W elég | változatlan |
| R7 | 100R | | változatlan |
| R8 | 100k | | változatlan |
| R10–R14 | 2k | LED-ellenállások | változatlan |
| R15 | 10k | | változatlan |
| R16, R17 | **1k** fémréteg 1% | PAD-osztó | új |
| R18 | **3k3** vagy 0 Ω átkötés | opcionális szűrő | új |
| R19 | **120k** 1% | VREF felső | új |
| R20 | **100k** 1% | VREF alsó | új |
| R21 | **100k** | DC-út C12 után | új |
| RV1–RV6 | B10k lineáris, 16 mm | `Pedal:POT_16MM` | változatlan |
| JP1 | 2 tűs tüskesor + jumper | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` | új |
| SW1 | 1×4 forgókapcsoló (pl. Alpha SR2511 3P4T, egy pólus) | | változatlan |
| SW2 | 3PDT nyomógombos lábkapcsoló (egy pólus használva) | | változatlan |
| D2–D6 | 3 mm LED | | változatlan |
| J2, J3 | 6,3 mm jack | | változatlan |
| J8 | DC aljzat 2,1 mm, középen negatív | | változatlan |
| ~~R3, R6, RV7, U2, C7, C8~~ | — | | kikerült |

Beszerzés Magyarországon: passzív alkatrészek Hestore/Lomex/TME, TLC2272 TME/Mouser. A TLC2272 elérhetőségét nem ellenőriztem. **Tartalék op-amp:** OPA2134PA (DIP-8, 5–36 V, FET-bemenetű). Ennek a közös módusú tartománya mindkét sínhez kb. 2,5 V-ra van, ezért vele a VREF legyen VCC/2 (R19 = 100k), és a tiszta kivezérlés kb. ±1,8 V csúcsra csökken. Ekkor a PAD mellett a puffer vágna előbb, nem a konverter. Ilyenkor szólj, és átméretezzük.

---

## 7. Számított és szimulált értékek

- VCC ≈ 8,69 V (9 V-os táp, D1 esése 150 mA-en). DSY_VIN ≈ 7,8 V.
- VREF = VCC × 100/220 ≈ 3,95 V. Időállandó ≈ 54,5 k × 47 µ ≈ 2,6 s, **kb. 10–15 s a teljes beállás**.
- Bemenet: egyenáramon 1 MΩ, 1 kHz-en 848 kΩ (C1 miatt). Felüláteresztők: C2/R2 1,6 Hz, PAD-csatolás kb. 8 Hz. RF-aluláteresztő: R1/C1 1,6 MHz.
- PAD (jack → Seed3 16. láb), a Seed3 bemeneti impedanciájától függően (5k / 10k / 30k):
  - JP1 zárva: −6,9 / −6,5 / −6,2 dB.
  - JP1 nyitva: −1,7 / −0,9 / −0,4 dB.
- 0 dBFS a jacken JP1 zárt állásában: +8,4 … +9,1 dBu (2,9–3,1 V csúcs).
- Bemeneti puffer (1 kHz, szimulálva): 3,5 V csúcsig 0,0003% THD, 3,7 V csúcsnál 0,44%, 3,9 V csúcsnál 2,1%. **A konverter előbb vág, mint a puffer.** A státusz LED tehát az analóg vágás előtt jelez.
- Kimenet (Seed3 → jack, 22k terheléssel): 1 kHz-en −0,05 dB, 20 Hz-en −0,2 dB. Az opcionális szűrővel 20 kHz-en −1,6 dB. Teljes kivezérlésnél (1,41 V csúcs) torzítás mérhetetlenül kicsi.
- Bekapcsolás:
  - A Seed3 bemenetén −0,17…+0,10 V tranziens.
  - A kimeneti jacken legfeljebb kb. 0,2 V-os, lecsengő lökés. A szimuláció −0,35 V-os értéke t = 0-nál a modell műterméke.
  - **Használati szabály:** a pedált a végfok előtt kell bekapcsolni.
- Gitár bedugása működés közben: nincs mérhető ugrás.
- A szimuláció módszertana és a teljes forrás a B. függelékben van. **Fontos korlát:** a TLC2272 viselkedési modelljét az adatlap határértékeiből építettem (GBW 2,2 MHz, SR 3,6 V/µs, A0 100 dB, közös módus VSS − 0,3 … VDD − 1,0 V, kimenet VSS + 0,05 … VDD − 0,35 V). A gyári TI makromodellt nem tudtam letölteni. Ha a TI PSpice/SPICE makromodell elérhető, futtasd újra vele is.

---

## 8. Firmware-változtatás

Fájl: `t3k_pedal.h`.

1. `constexpr float kInputLevelDbu = 2.2f;` → **`9.1f`** (errata: eredetileg 8.4f; a TAC5242 kb. 5 kΩ-os bemenetével a PAD −6,9 dB. Ideiglenes érték, a kalibrálás után a mért értékre cseréld, lásd 11. fejezet).
2. `kOutputLevelDbu = 2.2f` **változatlan**, mert a kimeneti út egységnyi erősítésű.
3. Írd át a konstans fölötti levezetést (Derivation) az új jelútra:
   ```
   jack -> C2 100n / R1 1k -> 3.95 V VREF bias (R2 1M) -> U1A TLC2272 unity buffer (VCC ~8.7 V)
        -> C12 10u -> PAD: R16 1k series, R17 1k + JP1 to GND (R21 100k DC path)
        -> Seed3 AUDIO_IN_1 -> TAC5242 single-ended AC-coupled, full scale 1.0 Vrms (+2.2 dBu)
   0 dBFS at the jack = 2.2 dBu + PAD attenuation (JP1 closed: 6.2..6.9 dB, depends on Seed3 input
   impedance; JP1 open: 0.4..1.7 dB). Measured value goes here.
   Headroom: U1A is clean to ~3.5 Vpk at the jack, above converter full scale with JP1 closed,
   so the converter (and the clip LED) clips first.
   ```
4. A JP1 állását a firmware nem érzékeli. Ha a felhasználó nyitott JP1-gyel használja, a konstans értéke 2.6–3.9 (mért). Javaslat v1.2-re: egy szabad GPIO-val olvasni a JP1 állását, és futásidőben választani a két kalibrált érték közül. **Most ne valósítsd meg.**
5. Fordítás és flashelés a repó README-je szerint: `git clone --recurse-submodules`, `arm-none-eabi` toolchain, `dfu-util`, `make`, a capture-ök feltöltése a companion appal: https://www.tone3000.com/diy-pedal/app. A `make LOGGING=1` USB-s soros naplót is ad.

---

## 9. KiCad munkafolyamat (Claude Code a felhasználó gépén)

**Előfeltételek:**
- KiCad 10 telepítve, `kicad-cli` a PATH-on.
- Python 3.
- A felhasználó csak keveset használt még KiCad-et: amit a GUI-ban kell csinálnia, azt lépésről lépésre írd le neki.

**Lépések:**
1. Ág létrehozása, majd az **eredeti** netlista exportja összevetéshez:
   `kicad-cli sch export netlist --format kicadsexpr -o tools/ref-4ab84df.net hardware/pcb/nam-pedal-diy.kicad_sch` (a repóban már megvan)
2. A `.kicad_sch` szerkesztése. A KiCad 10 fájlformátuma S-kifejezés (`version 20260306`).
   - **Javasolt mód:** szövegszerkesztés helyett Python-szkript, ami a meglévő szimbólumok értékét és bekötését módosítja, és új szimbólumpéldányokat ad hozzá a projektkönyvtárból vagy a KiCad alapkönyvtárából.
   - Új UUID-k kellenek, és a referenciák nem ütközhetnek.
   - A vezetékeket és címkéket a rácsra (1,27 mm) kell tenni.
   - Ha a szövegszerkesztés túl kockázatos, a GUI-ban végzett módosításhoz adj pontos, ellenőrzőlistás útmutatót, és a felhasználó csinálja meg.
   - Az U1 maradhat a projektkönyvtár TL072 szimbólumán (azonos lábkiosztás), csak a Value legyen `TLC2272`, a 3. egység tápja pedig `VCC`.
   - Új elkóknál a footprint 1-es pad-je a +.
3. ERC: `kicad-cli sch erc --severity-all --exit-code-violations -o erc.rpt hardware/pcb/nam-pedal-diy.kicad_sch`. Elfogadás: 0 hiba. Figyelmeztetés csak indoklással maradhat (pl. a 3V3_D nincs bekötve, mint a referenciában).
4. Netlista-export és összevetés az A. függelék JSON-jával (szkriptet írj rá: `tools/check_netlist.py`), lásd 10. fejezet.
5. BOM-export a README parancsával, és a `bom.csv` kézi frissítése (linkek, árak).
6. PDF-export: `kicad-cli sch export pdf -o hardware/pcb/schematic.pdf hardware/pcb/nam-pedal-diy.kicad_sch`.
7. **NYÁK (a felhasználó végzi a GUI-ban, te irányítod):**
   - A NYÁK frissítése a kapcsolásból (F8).
   - Az új alkatrészek elhelyezése, a törölt footprintek eltávolítása.
   - Irányelvek:
     - U1, C1, R1, R2 és C2 közel a bemeneti jackhez. A bemeneti nyomvonal rövid legyen, és földsík vegye körül.
     - C9 az U1 8. lábán. C15 és C16 R2 és R5 közelében.
     - Az analóg rész távol a Seed3 USB- és digitális oldalától.
     - Összefüggő GND-sík a 2. rétegen, ahogy a referenciában.
     - JP1 legyen hozzáférhető.
     - R18 footprintje 0 Ω-mal vagy átkötéssel is használható, C14 DNP.
   - DRC: `kicad-cli pcb drc --exit-code-violations -o drc.rpt hardware/pcb/nam-pedal-diy.kicad_pcb`. Elfogadás: 0 hiba.
   - Gerber és fúrás: a repó README-jében lévő `kicad-cli pcb export gerbers/drill` parancsokkal.
8. A NYÁK formája és a doboz egyelőre **nyitott** (12. fejezet). Ha a felhasználó egyedi formát kér, azt külön specifikáció rögzíti. Addig a referencia 1590XX méretű lapja marad.

---

## 10. Elfogadási feltételek

1. ERC: 0 hiba.
2. A netlista-összevetés (`tools/check_netlist.py`) hibátlanul lefut:
   - Az A. függelék minden alkatrészének minden lába pontosan a megadott hálón van. A kétlábú, polaritás nélküli alkatrészeknél a sorrend mindegy.
   - A spec hálónevei és a KiCad hálói között egy-egy értelmű megfeleltetés van. A nevesített hálók (`GND`, `VCC`, `VREF`, `IN`, `IN_DSY`, `OUT_DSY`, `OUT`, `DSY_VIN`, `+3.3VA` stb.) neve is egyezik.
   - A „változatlan” listában szereplő alkatrészek bekötése azonos a `tools/ref-4ab84df.net` szerintivel.
   - `R3`, `R6`, `RV7`, `U2`, `C7`, `C8` nem létezik, és nincs `+5V` háló.
3. BOM: a 6. fejezettel egyezik, C14 DNP-ként jelölve.
4. Firmware: lefordul, és a `kInputLevelDbu` értéke és kommentje a 8. fejezet szerinti.
5. DRC: 0 hiba (a NYÁK-lépés után).
6. Breadboard-mérések (a felhasználó végzi, te kiértékeled):
   - VCC 8,5–8,9 V.
   - VREF 3,90–4,00 V (≥ 15 s-mal bekapcsolás után).
   - U1 1. és 7. lába = VREF ± 20 mV.
   - Seed3 16. lába DC 0 ± 10 mV, kimeneti jack DC 0 ± 10 mV.
   - DSY_VIN 7,5–8,1 V.
   - A PAD csillapítása 100 Hz-es szinusszal, JP1 zárva: 6,0–7,0 dB.
   - A státusz LED kb. 2,9–3,1 V csúcsnál kezd villogni a jacken.
   - A kimeneti jacken a Seed3 teljes kivezérlésénél kb. 1,4 V csúcs.

---

## 11. Kalibrálás (`kInputLevelDbu`)

1. JP1 zárva, a gain gombok tetszőleges állásban. A kalibráció a konverter előtti analóg útra vonatkozik.
2. Adj 100 Hz-es szinuszt a bemeneti jackre (pl. az M-Audio M-Track Solo kimenetéről; a maximuma +4 dBu ≈ 1,23 Vrms, ez elég). Valódi effektív értéket mérő multiméterrel mérd meg:
   - `V1`: AC feszültség C12 + lábán (≈ a jack szintje, mert a puffer egységnyi erősítésű),
   - `V2`: AC feszültség a Seed3 16. lábán.
3. `A = 20·log10(V1/V2)` dB. `kInputLevelDbu = 2.2 + A`. Ez várhatóan 8,4–9,1.
4. Ellenőrzés: emeld a jelet, amíg a státusz LED villogni nem kezd. A jack ekkori effektív feszültségéből számolt dBu kb. 0,2 dB-lel lehet a konstans alatt, mert a küszöb 0,98 FS. Az M-Track kimenete ehhez valószínűleg kevés, ezért ez a lépés opcionális.

---

## 12. Nyitott kérdések és kockázatok

1. **A Seed3 bemeneti impedanciája ismeretlen.** A régi Seed adatlapja 30k-t írt, egy fórumos elemzés szerint ténylegesen kb. 13,6k volt. A Seed3 (TAC5242) más lehet. Ettől függ a PAD és a konstans, ezért mérni kell. A Seed3 adatlapjának (v2.1.0) 19. oldalán van gyári hangszer-be- és kimeneti mintakapcsolás. **Szerezd be, és hasonlítsd össze ezzel a tervvel.** Ha a gyári javaslat eltér (pl. védődiódák, szűrő a bemenet előtt), jelezd a felhasználónak, mielőtt beépíted.
2. **A Laney végfok:** típusa, érzékenysége és bemeneti impedanciája nem ellenőrzött. Ehhez a felhasználó fotót készít a végfokpanelről. A végfok-bemeneti jack beépítése külön feladat, nem ennek a repónak a része.
3. **Bekapcsolási lökés:** minden egytápos pedálra jellemző. A dokumentáció része a „pedál előbb, végfok utána” szabály. Ha zavaró, v1.2-ben jöhet egy kimeneti némítás (JFET/relé).
4. **Opcionális bemeneti lehúzó ellenállás:** R22 (2,2M) a jack felőli oldalon a földre, R2 2,2M-ra emelve. Így a bemeneti impedancia ≈ 1,1 MΩ marad, és a jack DC-szintje definiált. A szimuláció nem mutatott szükséget rá, ezért nincs benne.
5. **TLC2272 beszerzés:** ha nem kapható, lásd a tartalék op-ampot a 6. fejezetben.
7. **Kicsi kivezérlési tartalék (errata):** JP1 zárva a konverter a jacken 2,9–3,1 V csúcsnál vág, a puffer 3,5 V csúcsig tiszta. A tartalék tehát csak kb. 1 dB. Ha a Seed3 bemeneti impedanciája 5 kΩ-nál kisebbnek bizonyul, a PAD erősebb, és a puffer vághat előbb. A kalibráláskor (11. fejezet) ezt is nézd meg.
6. **Később, külön specifikációban:**
   - Zengető, delay és moduláció a firmware-ben (DaisySP; egy capture a Seed3 processzorának kb. 40%-át foglalja).
   - A NAM-blokk után a térhatású effektek.
   - JP1-érzékelés GPIO-n.
   - Sztereó kimenet (a Seed3 sztereó, a kit monó).
   - Egyedi doboz, vagy a pedál beépítése a Laney-be a kombó belső tápjáról.
   - Áram-visszacsatolás a Laney végfokán, csak előfok-modelleknél.

---

## 13. Hivatkozások

- Referencia repó: https://github.com/tone-3000/t3k-diy-pedal (MIT, commit `4ab84dfe…`)
- Építési útmutató: https://www.tone3000.com/guides/diy-pedal
- Tayda kit (referencia BOM-linkekhez): https://www.taydaelectronics.com/tone3000-diy-guitar-pedal-kit.html
- Daisy Seed3: https://daisy.audio/products/seed3
- Companion app: https://www.tone3000.com/diy-pedal/app
- A projekt bejelentése: https://www.tone3000.com/blog/tone3000-daisy-diy-pedal-kit
- TLC2272 (TI): https://www.ti.com/product/TLC2272
- TL072 közös módusú tartomány egytápos pedálban: https://fpgacpu.ca/bass/tl072_supply_bias.html
- Ennek a tervnek a vizuális kapcsolási rajza: https://claude.ai/artifact/ErkLDmJ6SSPqFAoCLoPqPW

---

## A. függelék – gépi olvasható netlista (v1.1, az összevetés alapja)

Formátum:
- `two`: kétlábú, polaritás nélküli alkatrész, a két háló sorrendje mindegy.
- `pins`: lábnév vagy lábszám → háló.
- Elkónál a `+`/`-` a footprint 1-es és 2-es pad-je.
- A D1-nél a 1N5817 szimbólum lábai: K = 1, A = 2.
- Az `unchanged` listában szereplő alkatrészeket a referencia netlistájával kell összevetni.

Az összevető szkript (`tools/check_netlist.py`) algoritmusa:
1. Olvasd be a KiCad `kicadsexpr` netlistát: `(nets (net (name ..) (node (ref ..) (pin ..)) ...))`.
2. Lábnevek leképezése: elkónál `+` = 1, `-` = 2; D1-nél `K` = 1, `A` = 2; U1 és A1 lábszámai közvetlenül.
3. Minden spec-alkatrészre és lábra kérd le a KiCad-hálót. A `two` típusnál a két KiCad-háló halmaza feleljen meg a két spec-hálónak.
4. Építs `spec_net → kicad_net` leképezést. Hiba, ha egy spec-hálóhoz több KiCad-háló tartozik, vagy két spec-háló ugyanarra a KiCad-hálóra esik.
5. A `named_nets` hálók KiCad-neve egyezzen (a vezető `/` hierarchiajelet hagyd figyelmen kívül).
6. Az `unchanged` alkatrészek minden lábának hálója, a hálók nevével együtt, egyezzen a `tools/ref-4ab84df.net`-tel. A belső hálóknál elég, ha ugyanazokhoz a lábakhoz csatlakoznak.
7. A `removed` alkatrészek és a `forbidden_nets` ne létezzenek.
8. A `values` mező a Value-mezővel egyezzen (kis- és nagybetű, valamint µ és u közti különbség nem számít). A `values`-ban nem szereplő alkatrészek értéke a referencia-netlistáéval egyezzen. A DNP a KiCad DNP-attribútuma; a `dnp` listában szereplők legyenek DNP-k, más ne.

```json
{
 "version": "1.1",
 "reference_commit": "4ab84dfea8fbb4399c83f6ecb81f89c542e2fb91",
 "named_nets": [
  "GND",
  "VCC",
  "VREF",
  "IN",
  "IN_DSY",
  "OUT_DSY",
  "OUT",
  "DSY_VIN",
  "+3.3VA",
  "INPUT_VOL",
  "OUTPUT_VOL",
  "BASS",
  "MID",
  "TREBLE",
  "NOISE_GATE",
  "FTSW",
  "ROTARY1",
  "ROTARY2",
  "ROTARY3",
  "ROTARY4",
  "LED1",
  "LED2",
  "LED3",
  "LED4",
  "LED5"
 ],
 "parts": {
  "D1": {
   "pins": {
    "A": "DC_IN_P",
    "K": "VCC"
   }
  },
  "C3": {
   "pins": {
    "+": "VCC",
    "-": "GND"
   }
  },
  "C6": {
   "two": [
    "VCC",
    "GND"
   ]
  },
  "C9": {
   "two": [
    "VCC",
    "GND"
   ]
  },
  "R4": {
   "two": [
    "VCC",
    "DSY_VIN_F"
   ]
  },
  "C10": {
   "pins": {
    "+": "DSY_VIN_F",
    "-": "GND"
   }
  },
  "R9": {
   "two": [
    "DSY_VIN_F",
    "DSY_VIN"
   ]
  },
  "C11": {
   "pins": {
    "+": "DSY_VIN",
    "-": "GND"
   }
  },
  "R19": {
   "two": [
    "VCC",
    "VREF"
   ]
  },
  "R20": {
   "two": [
    "VREF",
    "GND"
   ]
  },
  "C15": {
   "pins": {
    "+": "VREF",
    "-": "GND"
   }
  },
  "C16": {
   "two": [
    "VREF",
    "GND"
   ]
  },
  "C2": {
   "two": [
    "IN",
    "N_C2"
   ]
  },
  "R1": {
   "two": [
    "N_C2",
    "U1A_INP"
   ]
  },
  "C1": {
   "two": [
    "U1A_INP",
    "GND"
   ]
  },
  "R2": {
   "two": [
    "U1A_INP",
    "VREF"
   ]
  },
  "U1": {
   "pins": {
    "1": "U1A_OUT",
    "2": "U1A_OUT",
    "3": "U1A_INP",
    "4": "GND",
    "5": "U1B_INP",
    "6": "U1B_OUT",
    "7": "U1B_OUT",
    "8": "VCC"
   }
  },
  "C12": {
   "pins": {
    "+": "U1A_OUT",
    "-": "N_PAD"
   }
  },
  "R16": {
   "two": [
    "N_PAD",
    "IN_DSY"
   ]
  },
  "R17": {
   "two": [
    "IN_DSY",
    "N_JP"
   ]
  },
  "JP1": {
   "two": [
    "N_JP",
    "GND"
   ]
  },
  "R21": {
   "two": [
    "IN_DSY",
    "GND"
   ]
  },
  "R18": {
   "two": [
    "OUT_DSY",
    "N_R18"
   ]
  },
  "C14": {
   "two": [
    "N_R18",
    "GND"
   ],
   "dnp": true
  },
  "C4": {
   "two": [
    "N_R18",
    "U1B_INP"
   ]
  },
  "R5": {
   "two": [
    "U1B_INP",
    "VREF"
   ]
  },
  "R7": {
   "two": [
    "U1B_OUT",
    "N_R7"
   ]
  },
  "C5": {
   "two": [
    "N_R7",
    "OUT"
   ]
  },
  "R8": {
   "two": [
    "OUT",
    "GND"
   ]
  },
  "A1": {
   "pins": {
    "16": "IN_DSY",
    "18": "OUT_DSY",
    "39": "DSY_VIN",
    "20": "GND",
    "40": "GND",
    "21": "+3.3VA",
    "22": "INPUT_VOL",
    "23": "OUTPUT_VOL",
    "24": "BASS",
    "25": "MID",
    "26": "TREBLE",
    "27": "NOISE_GATE",
    "30": "FTSW",
    "31": "LED1",
    "32": "LED2",
    "33": "LED3",
    "34": "LED4",
    "35": "LED5",
    "2": "ROTARY4",
    "3": "ROTARY3",
    "4": "ROTARY2",
    "5": "ROTARY1"
   }
  }
 },
 "values": {
  "D1": "1N5817",
  "C6": "100n",
  "C9": "100n",
  "R4": "3R3",
  "R9": "3R3",
  "R19": "120k",
  "R20": "100k",
  "C15": "47u/25V",
  "C16": "100n",
  "C2": "100n",
  "R1": "1k",
  "C1": "100p",
  "R2": "1M",
  "U1": "TLC2272",
  "C12": "10u/25V",
  "R16": "1k",
  "R17": "1k",
  "JP1": "Jumper_2_Open",
  "R21": "100k",
  "R18": "3k3",
  "C14": "1n5",
  "C4": "1u",
  "R5": "1M",
  "R7": "100R",
  "C5": "2u2",
  "R8": "100k"
 },
 "dnp": [
  "C14"
 ],
 "unchanged": [
  "J2",
  "J3",
  "J8",
  "R10",
  "R11",
  "R12",
  "R13",
  "R14",
  "R15",
  "RV1",
  "RV2",
  "RV3",
  "RV4",
  "RV5",
  "RV6",
  "D2",
  "D3",
  "D4",
  "D5",
  "D6",
  "SW1",
  "SW2"
 ],
 "removed": [
  "R3",
  "R6",
  "RV7",
  "U2",
  "C7",
  "C8"
 ],
 "forbidden_nets": [
  "+5V"
 ]
}
```

---

## B. függelék – szimuláció (ngspice 42)

Futtatás: `python3 run.py v11` (`ngspice` a PATH-on). Kimenet: munkapontok, AC-válasz (PAD be/ki, Seed3 bemenet 5k/10k/30k), bemeneti impedancia, kimeneti válasz 22k-val, kivezérlés/THD, bekapcsolási és bedugási tranziens. A `v1` változat az előző (VREF = VCC/2, C5 = 1µ) változatot futtatja összehasonlításként.

`models.inc`:
```spice
* Behavioral TLC2272-like op-amp, built from datasheet limits (typ unless noted)
*   GBW 2.2 MHz, SR 3.6 V/us, A0 = 100 dB
*   input common-mode range: VSS-0.3 .. VDD-1.0 (min spec at +-5 V)
*   output swing: VSS+0.05 .. VDD-0.35 (typ at 1 mA)
.subckt OPA inp inn out vdd vss
Bmid mid 0 V = (V(vdd)+V(vss))/2
Bcm inpi 0 V = min(max(V(inp), V(vss)-0.3), V(vdd)-1.0)
Bgm mid n1 I = min(max(0.0138*(V(inpi)-V(inn)), -3.6e-3), 3.6e-3)
C1 n1 mid 1n
R1 n1 mid 7.2Meg
Bh hi 0 V = V(vdd)-0.5
Bl lo 0 V = V(vss)+0.5
Dh n1 hi DCLAMP
Dl lo n1 DCLAMP
Bo oi 0 V = min(max(V(n1), V(vss)+0.05), V(vdd)-0.35)
Ro oi out 50
Rq vdd vss 4k
.model DCLAMP D(Is=1e-12 N=0.5)
.ends OPA

.model D1N5817 D(Is=31.7u Rs=0.051 N=1.373 Cjo=190p M=0.3 Vj=0.35 BV=20 IBV=1m)
```

`run.py`:
```python
"""ngspice checks for the Daisy NAM pedal analog path (v1 and v1.1 variants)."""
import os
import re
import subprocess
import sys

MODELS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models.inc')).read()


def circuit(rb='1Meg', rpd=None, pad=True, rin='30k', r18='0.01', c14=None,
            vdc='DC 9', vin='DC 0', vseed='DC 0', pickup=False, plug_at=None, r19='100k', c5='1u'):
    rpd_line = f"R22 tip 0 {rpd}" if rpd else "Rleak tip 0 1T"
    c14_line = f"C14 r18b 0 {c14}" if c14 else ""
    jp = "0.01" if pad else "1G"
    if pickup:
        # passive pickup: 3 H, 8 k, 470 pF cable; optional plug-in switch
        if plug_at is None:
            src = "Vin pu 0 {}\nRpu pu pl 8k\nLpu pl tip 3\nCcab tip 0 470p".format(vin)
        else:
            src = ("Vin pu 0 {}\nRpu pu pl 8k\nLpu pl pk 3\nCcab pk 0 470p\n"
                   "Vsw ctl 0 PWL(0 0 {t} 0 {t2} 1)\n"
                   "S1 pk tip ctl 0 SWM\n.model SWM sw(Vt=0.5 Ron=0.1 Roff=1e12)").format(
                vin, t=plug_at, t2=plug_at + 1e-6)
    else:
        src = f"Vin tip 0 {vin}"
    return f"""* daisy nam pedal analog path
{MODELS}
Vdc dcin 0 {vdc}
D1 dcin vcc D1N5817
C3 vcc 0 100u
C6 vcc 0 100n
C9 vcc 0 100n
R19 vcc vref {r19}
R20 vref 0 100k
C15 vref 0 47u
C16 vref 0 100n
R4 vcc m1 3.3
C10 m1 0 100u
R9 m1 dsy 3.3
C11 dsy 0 100u
Rseedpwr dsy 0 57
* --- input ---
{src}
{rpd_line}
C2 tip c2b 100n
R1 c2b inp 1k
C1 inp 0 100p
R2 inp vref {rb}
XU1A inp out1 out1 vcc 0 OPA
C12 out1 c12b 10u
R16 c12b seedin 1k
R17 seedin jp 1k
Rjp jp 0 {jp}
R21 seedin 0 100k
Rseedin seedin 0 {rin}
* --- output ---
Vseed sosrc 0 {vseed}
Rso sosrc so 100
R18 so r18b {r18}
{c14_line}
C4 r18b inp2 1u
R5 inp2 vref 1Meg
XU1B inp2 out2 out2 vcc 0 OPA
R7 out2 r7b 100
C5 r7b jout {c5}
R8 jout 0 100k
Ramp jout 0 22k
"""


def ngspice(net, control):
    deck = net + "\n.control\n" + control + "\n.endc\n.end\n"
    r = subprocess.run(['ngspice', '-b'], input=deck, capture_output=True, text=True, timeout=600)
    out = r.stdout + r.stderr
    if 'error' in out.lower() and 'no error' not in out.lower():
        errs = [l for l in out.splitlines() if 'rror' in l]
        if errs:
            print('NGSPICE ERR:', errs[:5])
    return out


def grab(out, key):
    m = re.search(rf'^{re.escape(key)}\s*=\s*([-+0-9.eE]+)', out, re.M)
    return float(m.group(1)) if m else None


def section(t):
    print('\n=== ' + t + ' ===')


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else 'v1'
    V = dict(rb='1Meg', rpd=None) if variant == 'v1' else dict(rb='1Meg', rpd=None, r19='120k', c5='2.2u')
    print('VARIANT', variant, V)

    # 1) DC operating point
    section('DC operating point (9 V adapter, Seed3 drawing 150 mA)')
    out = ngspice(circuit(**V), "op\nprint v(vcc) v(vref) v(out1) v(out2) v(c12b) v(seedin) v(jout) v(dsy) v(inp) v(inp2)")
    for k in ['v(vcc)', 'v(vref)', 'v(inp)', 'v(out1)', 'v(c12b)', 'v(seedin)', 'v(inp2)', 'v(out2)', 'v(jout)', 'v(dsy)']:
        print(f"  {k:10s} = {grab(out, k):8.4f} V")

    # 2) AC response
    section('AC: jack -> Seed3 AUDIO_IN_1 (dB), and input impedance')
    for pad in (True, False):
        for rin in ('5k', '10k', '30k'):
            net = circuit(**V, pad=pad, rin=rin, vin='DC 0 AC 1')
            ctl = "ac dec 50 1 100k\n" + "\n".join(
                f"meas ac g{f} find vdb(seedin) at={f}" for f in (10, 20, 82, 1000, 10000, 20000))
            o = ngspice(net, ctl)
            g = {f: grab(o, f'g{f}') for f in (10, 20, 82, 1000, 10000, 20000)}
            print(f"  pad={'on ' if pad else 'off'} Rin_seed={rin:>3s}: " +
                  "  ".join(f"{f}Hz {g[f]:+.2f}" for f in g))
    net = circuit(**V, vin='DC 0 AC 1')
    o = ngspice(net, "ac lin 1 1k 1k\nlet z = mag(v(tip)/i(vin))\nprint z")
    z = grab(o, 'z')
    print(f"  input impedance at 1 kHz: {z/1e3:.0f} kOhm")

    section('AC: Seed3 AUDIO_OUT_1 -> output jack into 22k power-amp input (dB)')
    for r18, c14, lab in (('0.01', None, 'link'), ('3.3k', '1.5n', '3k3+1n5')):
        net = circuit(**V, vseed='DC 0 AC 1', r18=r18, c14=c14)
        ctl = "ac dec 50 1 100k\n" + "\n".join(f"meas ac g{f} find vdb(jout) at={f}" for f in (10, 20, 1000, 20000))
        o = ngspice(net, ctl)
        print(f"  R18/C14 {lab:8s}: " + "  ".join(f"{f}Hz {grab(o, f'g{f}'):+.2f}" for f in (10, 20, 1000, 20000)))

    # 3) Headroom of the input buffer
    section('Headroom: 1 kHz sine at the jack, THD at U1A output and peak at Seed3 pin')
    for a in (1.0, 2.0, 2.9, 3.2, 3.5, 3.7, 3.9, 4.2):
        net = circuit(**V, vin=f'SIN(0 {a} 1k)')
        ctl = ("tran 2u 12m 2m\nfourier 1k v(out1)\nmeas tran pk max v(seedin) from=4m to=12m\n"
               "meas tran pkn min v(seedin) from=4m to=12m")
        o = ngspice(net, ctl)
        thd = re.search(r'THD:\s*([0-9.eE+-]+)', o)
        print(f"  {a:3.1f} Vpk in: THD(out1) = {float(thd.group(1)):.4f} %   Seed pin {grab(o,'pk'):+.3f}/{grab(o,'pkn'):+.3f} V"
              + ("   (> 1.414 V = converter full scale)" if grab(o, 'pk') > 1.414 else ""))

    section('Output buffer: Seed3 full scale (1.414 Vpk) at 1 kHz')
    o = ngspice(circuit(**V, vseed='SIN(0 1.414 1k)'), "tran 2u 12m 2m\nfourier 1k v(out2)\nmeas tran pk max v(jout) from=4m to=12m")
    print(f"  THD(out2) = {float(re.search(r'THD:\s*([0-9.eE+-]+)', o).group(1)):.4f} %, jack peak {grab(o,'pk'):.3f} V")

    # 4) Power-up transient (adapter plugged in)
    section('Power-up: 9 V applied at t=0, transients over 8 s')
    net = circuit(**V, vdc='PWL(0 0 1m 9)')
    ctl = ("tran 1m 8 0 1m uic\nmeas tran smax max v(seedin)\nmeas tran smin min v(seedin)\n"
           "meas tran jmax max v(jout)\nmeas tran jmin min v(jout)\nmeas tran vr find v(vref) at=8\n"
           "meas tran o1 find v(out1) at=8")
    o = ngspice(net, ctl)
    print(f"  Seed3 input pin: {grab(o,'smin'):+.3f} .. {grab(o,'smax'):+.3f} V   (abs max of codec input unknown; keep small)")
    print(f"  output jack:     {grab(o,'jmin'):+.3f} .. {grab(o,'jmax'):+.3f} V   (thump into the power amp)")
    print(f"  at 8 s: VREF {grab(o,'vr'):.3f} V, U1A out {grab(o,'o1'):.3f} V")

    # 5) Plug-in transient: guitar cable plugged in while powered
    section('Plug-in: guitar (8k + 3H + 470p cable) connected at t=0.5 s')
    net = circuit(**V, pickup=True, plug_at=0.5)
    ctl = ("tran 100u 2.5 0.4\nmeas tran smax max v(seedin) from=0.5 to=2.5\nmeas tran smin min v(seedin) from=0.5 to=2.5\n"
           "meas tran omin min v(out1) from=0.5 to=2.5\nmeas tran omax max v(out1) from=0.5 to=2.5\n"
           "meas tran tb find v(tip) at=0.49")
    o = ngspice(net, ctl)
    print(f"  jack tip before plug-in: {grab(o,'tb'):+.3f} V")
    print(f"  U1A output swing: {grab(o,'omin'):.3f} .. {grab(o,'omax'):.3f} V   (VREF 4.3 V idle)")
    print(f"  Seed3 input pin:  {grab(o,'smin'):+.3f} .. {grab(o,'smax'):+.3f} V   (full scale +-1.414 V)")


if __name__ == '__main__':
    main()
```
