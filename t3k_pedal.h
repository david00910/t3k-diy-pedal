// T3K Pedal Header
// Pin definitions for the T3K Pedal board (Daisy Seed), derived from the
// nam-pedal-diy KiCad netlist.
//
// IMPORTANT: Sw and LED values are *logical* Daisy pin numbers (seed::Dn),
// as expected by DaisySeed::GetPin(), NOT physical 40-pin header numbers.
// Header pins 1..15 map to D0..D14 (header = D + 1); header pins 22..37 map
// to D15..D30 (header = D + 7).

namespace t3k_pedal {

// ── Analog level reference ────────────────────────────────────────────────
//
// The input "calibration value" in the TONE3000 sense: the level at the
// input jack that reaches 0 dBFS at the converter, in dBu. On an audio
// interface this is a user setting (max input level at minimum gain); on the
// T3K Pedal the whole analog path is known, so it is a constant.
//
// Derivation (hardware/pcb schematic v1.1, Daisy Seed3 datasheet v2.1.0, TI
// TAC5242 datasheet):
//   jack -> C2 100n / R1 1k -> 3.95 V VREF bias (R2 1M)
//        -> U1A TLC2272 unity buffer (VCC ≈ 8.7 V)
//        -> C12 10u -> PAD: R16 1k series, R17 1k + JP1 to GND (R21 100k DC path)
//        -> Seed3 AUDIO_IN_1
//        -> TAC5242, pin-strapped single-ended AC-coupled (MD5=1, MD4=0):
//           full scale = 1.0 Vrms  ("0 dBFS @ 1 Vrms" in the Seed3 datasheet)
//           = 20·log10(1.0 / 0.775) = +2.2 dBu at AUDIO_IN_1
//   0 dBFS at the jack = 2.2 dBu + PAD attenuation
//     JP1 closed: 6.2..6.9 dB, depending on the Seed3 input impedance
//                 (≈ 5 kΩ gives 6.9 dB)          -> 8.4..9.1 dBu
//     JP1 open:   0.4..1.7 dB                    -> 2.6..3.9 dBu
//
// 9.1 assumes JP1 closed and is provisional: replace it with the measured
// value after calibration (docs/SPEC.md §11). The firmware cannot sense JP1.
//
// Headroom note: U1A is clean to ~3.5 V peak at the jack, above converter
// full scale with JP1 closed, so the converter (and the clip LED) clips first.
constexpr float kInputLevelDbu = 9.1f;

// The output side: TAC5242 single-ended line-out, 0 dBFS = 1.0 Vrms
// -> R18 3k3 (C14 not fitted) -> C4 -> U1B unity buffer -> R7/C5 -> jack.
// Unity gain, so the same number.
constexpr float kOutputLevelDbu = 2.2f;

class T3kPedal {
public:
  enum Sw {
    FOOTSWITCH = 23, // header 30 (PA4)  net /FTSW, momentary SPDT to GND
    // Rotary preset switch: one common pin per position, grounded
    // when that position is selected, floating otherwise.
    // NOTE: the switch's physical position order is the reverse of the PCB
    // net names (turning to position 1 grounds net /ROTARY4, etc.), so the
    // mapping here is mirrored to make position N select preset N / LED N.
    ROTARY_1 = 1, // header 2 (PC11)  net /ROTARY4  <- physical position 1
    ROTARY_2 = 2, // header 3 (PC10)  net /ROTARY3  <- physical position 2
    ROTARY_3 = 3, // header 4 (PC9)   net /ROTARY2  <- physical position 3
    ROTARY_4 = 4  // header 5 (PC8)   net /ROTARY1  <- physical position 4
  };

  // Index into the ADC channel array (see kKnobPins in t3k_pedal.cpp),
  // not a Seed pin number. kKnobPins must list pins in this same order.
  // Order follows the PCB: ADC_0..ADC_5 (header 22..27, seed::A0..A5).
  enum Knob {
    INPUT_GAIN = 0,           // ADC_0  net /INPUT_VOL
    OUTPUT_VOLUME = 1,        // ADC_1  net /OUTPUT_VOL
    BASS = 2,                 // ADC_2  net /BASS
    MID = 3,                  // ADC_3  net /MID
    TREBLE = 4,               // ADC_4  net /TREBLE
    NOISE_GATE_THRESHOLD = 5, // ADC_5  net /NOISE_GATE
  };

  // LEDs: anode -> series resistor -> Daisy pin, cathode -> GND (active high).
  enum LED {
    LED_STATUS = 28,   // header 35 (PA2)  net /LED5, next to footswitch
    LED_PRESET_1 = 24, // header 31 (PA1)  net /LED1
    LED_PRESET_2 = 25, // header 32 (PA0)  net /LED2
    LED_PRESET_3 = 26, // header 33 (PD11) net /LED3
    LED_PRESET_4 = 27  // header 34 (PG9)  net /LED4
  };
};
} // namespace t3k_pedal
