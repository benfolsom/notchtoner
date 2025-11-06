# White Noise Notch Therapy Tone Generator

A simple Python script to generate white noise with a notch filter for tinnitus therapy.

## What is Notch Therapy?

Notch therapy is an approach for tinnitus treatment. It works by playing white noise with a specific frequency removed (notched out) - the frequency that matches your tinnitus ringing. Studies suggest that repeated listening can reduce tinnitus severity over time.

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Basic usage - notch out a frequency (e.g., 8000 Hz):
```bash
python notch_therapy.py -f 8000
```

### Command Line Options

- `-f, --frequency`: **(Required)** The frequency to notch out in Hz (e.g., 8000 for 8 kHz)
- `-d, --duration`: Duration in seconds (default: 60)
- `-v, --volume`: Volume level from 0.0 to 1.0 (default: 0.2)
- `-q, --quality`: Notch filter Q factor - higher means narrower notch (default: 30)

### Examples

Play for 5 minutes at a specific frequency:
```bash
python notch_therapy.py -f 12000 -d 300
```

Adjust volume to 30%:
```bash
python notch_therapy.py -f 8000 -v 0.3
```

Lower frequencies (e.g., 1000 Hz) with custom duration:
```bash
python notch_therapy.py -f 1000 -d 120
```

Use a wider notch filter:
```bash
python notch_therapy.py -f 8000 -q 15
```

## How to Find Your Frequency

You may need to experiment to find the frequency that matches your tinnitus. Common tinnitus frequencies range from 1000 Hz to 8000 Hz, though they can be higher.

You can use an online tone generator or the script itself to help identify your frequency (though this script only generates notched white noise, not pure tones).

## Notes

- Start with a low volume and gradually increase to a comfortable level
- Recommended listening time: about 1 hour per session
- For best results, use daily
- This is not medical advice - consult with a healthcare professional about tinnitus treatment

## Stopping Playback

Press `Ctrl+C` to stop playback at any time.
