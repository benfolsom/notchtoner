#!/usr/bin/env python3
"""
White Noise Notch Therapy Tone Generator

Generates white noise with a notch filter to remove a specific frequency.
This is used for tinnitus therapy - the notch frequency should match
the frequency of the ringing in your ears.
"""

import argparse
import sys
import time

import numpy as np
import sounddevice as sd
from scipy import signal


def create_notch_filter(notch_freq, sample_rate=44100, quality_factor=30):
    """
    Create a notch filter to remove a specific frequency.

    Args:
        notch_freq: Frequency to remove (Hz)
        sample_rate: Sample rate (Hz)
        quality_factor: Q factor - higher means narrower notch

    Returns:
        b, a: Filter coefficients
    """
    # Design notch filter
    b, a = signal.iirnotch(notch_freq, quality_factor, sample_rate)
    return b, a


def generate_notched_white_noise(
    notch_freq, duration=60, sample_rate=44100, quality_factor=30, volume=0.2
):
    """
    Generate white noise with a notch filter at the specified frequency.

    Args:
        notch_freq: Frequency to notch out (Hz)
        duration: Duration in seconds
        sample_rate: Sample rate (Hz)
        quality_factor: Q factor for notch filter
        volume: Volume level (0.0 to 1.0)

    Returns:
        Filtered white noise audio signal
    """
    # Generate white noise
    num_samples = int(duration * sample_rate)
    white_noise = np.random.randn(num_samples)

    # Create and apply notch filter
    b, a = create_notch_filter(notch_freq, sample_rate, quality_factor)
    notched_noise = signal.lfilter(b, a, white_noise)

    # Normalize and apply volume
    notched_noise = notched_noise / np.max(np.abs(notched_noise))
    notched_noise = notched_noise * volume

    return notched_noise.astype(np.float32)


def play_test_tone(frequency, duration=5, volume=0.2):
    """
    Generate and play a test tone using streaming to help identify tinnitus frequency.

    Args:
        frequency: Frequency of the test tone (Hz)
        duration: Duration in seconds
        volume: Volume level (0.0 to 1.0)
    """
    print(f"Playing test tone at {frequency} Hz...")
    print(f"Duration: {duration} seconds")
    print(f"Volume: {volume * 100:.0f}%")
    print("\nListening for a tone that matches your tinnitus ringing...")

    sample_rate = 44100

    # Tracking variables
    elapsed_samples = [0]
    total_samples = int(duration * sample_rate)
    stop_flag = [False]

    def audio_callback(outdata, frames, time_info, status):
        if status:
            print(f"Status: {status}")

        # Check if we've been asked to stop
        if stop_flag[0]:
            raise sd.CallbackStop()

        # Check if we've reached the duration
        if elapsed_samples[0] >= total_samples:
            raise sd.CallbackStop()

        # Calculate how many samples to generate
        samples_to_generate = min(frames, total_samples - elapsed_samples[0])

        # Generate time array for this chunk
        t = (elapsed_samples[0] + np.arange(samples_to_generate)) / sample_rate

        # Generate sine wave
        tone = np.sin(2 * np.pi * frequency * t) * volume

        # Write to output buffer
        outdata[:samples_to_generate, 0] = tone.astype(np.float32)

        # If we generated fewer samples than requested, fill the rest with silence
        if samples_to_generate < frames:
            outdata[samples_to_generate:, 0] = 0

        # Update elapsed time
        elapsed_samples[0] += samples_to_generate

    print("\nPlaying... Press Ctrl+C to stop")

    try:
        with sd.OutputStream(
            samplerate=sample_rate, channels=1, callback=audio_callback, dtype="float32"
        ):
            # Sleep in small chunks for better Ctrl+C responsiveness
            start_time = time.time()
            while time.time() - start_time < duration:
                time.sleep(0.1)  # Check every 100ms
        print("\nPlayback complete!")
    except KeyboardInterrupt:
        stop_flag[0] = True
        time.sleep(0.2)  # Give callback time to stop
        print(
            f"\nPlayback stopped by user after {elapsed_samples[0] / sample_rate:.1f} seconds."
        )
    except Exception as e:
        print(f"\nError during playback: {e}")
        print("\nTroubleshooting:")
        print("- Run with --list-devices to see available audio devices")
        print("- Use --device <number> to select a specific device")
        print(
            "- Check if your audio system is working (try playing audio in another app)"
        )


def play_notched_white_noise(notch_freq, duration=60, volume=0.2, quality_factor=30):
    """
    Generate and play notched white noise using streaming callback.

    Args:
        notch_freq: Frequency to notch out (Hz)
        duration: Duration in seconds
        volume: Volume level (0.0 to 1.0)
        quality_factor: Q factor for notch filter
    """
    print(f"Generating white noise with notch at {notch_freq} Hz...")
    print(f"Duration: {duration} seconds ({duration / 60:.1f} minutes)")
    print(f"Volume: {volume * 100:.0f}%")

    sample_rate = 44100

    # Create the notch filter
    b, a = create_notch_filter(notch_freq, sample_rate, quality_factor)

    # Create filter state to maintain continuity
    zi = signal.lfilter_zi(b, a) * 0

    # Tracking variables
    elapsed_samples = [0]
    total_samples = int(duration * sample_rate)
    last_progress = [0]
    stop_flag = [False]

    def audio_callback(outdata, frames, time_info, status):
        nonlocal zi

        if status:
            print(f"Status: {status}")

        # Check if we've been asked to stop
        if stop_flag[0]:
            raise sd.CallbackStop()

        # Check if we've reached the duration
        if elapsed_samples[0] >= total_samples:
            raise sd.CallbackStop()

        # Calculate how many samples to generate
        samples_to_generate = min(frames, total_samples - elapsed_samples[0])

        # Generate white noise
        white_noise = np.random.randn(samples_to_generate)

        # Apply notch filter with state
        notched_noise, zi = signal.lfilter(b, a, white_noise, zi=zi)

        # Apply volume directly (white noise is already normalized around -1 to 1)
        # The notch filter preserves this range, so we don't need to normalize
        notched_noise = notched_noise * volume

        # Clip to prevent any potential overflow
        notched_noise = np.clip(notched_noise, -1.0, 1.0)

        # Write to output buffer
        outdata[:samples_to_generate, 0] = notched_noise.astype(np.float32)

        # If we generated fewer samples than requested, fill the rest with silence
        if samples_to_generate < frames:
            outdata[samples_to_generate:, 0] = 0

        # Update elapsed time
        elapsed_samples[0] += samples_to_generate

        # Show progress every minute
        elapsed_seconds = elapsed_samples[0] / sample_rate
        elapsed_minutes = int(elapsed_seconds / 60)
        if elapsed_minutes > last_progress[0] and elapsed_minutes > 0:
            print(f"  {elapsed_minutes} minutes elapsed...")
            last_progress[0] = elapsed_minutes

    print("\nPlaying... Press Ctrl+C to stop")

    try:
        with sd.OutputStream(
            samplerate=sample_rate, channels=1, callback=audio_callback, dtype="float32"
        ):
            # Sleep in small chunks for better Ctrl+C responsiveness
            start_time = time.time()
            while time.time() - start_time < duration:
                time.sleep(0.1)  # Check every 100ms
        print("\nPlayback complete!")
    except KeyboardInterrupt:
        stop_flag[0] = True
        time.sleep(0.2)  # Give callback time to stop
        print(
            f"\nPlayback stopped by user after {elapsed_samples[0] / sample_rate:.1f} seconds."
        )
    except Exception as e:
        print(f"\nError during playback: {e}")
        print("\nTroubleshooting:")
        print("- Run with --list-devices to see available audio devices")
        print("- Use --device <number> to select a specific device")
        print(
            "- Check if your audio system is working (try playing audio in another app)"
        )


def list_audio_devices():
    """List all available audio devices."""
    print("Available audio devices:")
    print("=" * 70)
    devices = sd.query_devices()
    if devices is None or len(devices) == 0:
        print("No audio devices found!")
        print("\nThis could mean:")
        print("- You're running in WSL without audio support")
        print("- No audio backend is installed (try: sudo apt install pulseaudio)")
        print("- Audio permissions issue")
        return False

    for i, device in enumerate(devices):
        print(f"\nDevice {i}: {device['name']}")
        print(
            f"  Inputs: {device['max_input_channels']}, Outputs: {device['max_output_channels']}"
        )
        print(f"  Default sample rate: {device['default_samplerate']}")

    default_input, default_output = sd.default.device
    print(f"\nDefault input device: {default_input}")
    print(f"Default output device: {default_output}")
    print("=" * 70)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Generate white noise with a notch filter for tinnitus therapy"
    )
    parser.add_argument(
        "-f",
        "--frequency",
        type=float,
        required=False,
        help="Frequency in Hz (e.g., 8000 for 8 kHz)",
    )
    parser.add_argument(
        "-t",
        "--test",
        action="store_true",
        help="Play a test tone instead of notched white noise (to find your tinnitus frequency)",
    )
    parser.add_argument(
        "-d",
        "--duration",
        type=int,
        default=None,
        help="Duration in seconds (default: 60 for therapy, 5 for test tone)",
    )
    parser.add_argument(
        "-v",
        "--volume",
        type=float,
        default=0.2,
        help="Volume level from 0.0 to 1.0 (default: 0.2)",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=float,
        default=30,
        help="Notch filter Q factor - higher = narrower notch (default: 30)",
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="List all available audio devices and exit",
    )
    parser.add_argument(
        "--device",
        type=int,
        default=None,
        help="Select specific output device by number (use --list-devices to see options)",
    )

    args = parser.parse_args()

    # Handle device listing
    if args.list_devices:
        list_audio_devices()
        return

    # Check if frequency is provided (not needed for --list-devices)
    if args.frequency is None:
        parser.error(
            "the following arguments are required: -f/--frequency (unless using --list-devices)"
        )

    # Set the device if specified
    if args.device is not None:
        try:
            sd.default.device = args.device
            device_info = sd.query_devices(args.device)
            print(f"Using audio device {args.device}: {device_info['name']}")
        except Exception as e:
            print(f"Error setting device {args.device}: {e}")
            print("\nRun with --list-devices to see available devices")
            return

    # Set default duration based on mode
    if args.duration is None:
        args.duration = 5 if args.test else 60

    # Validate inputs
    if args.frequency <= 0 or args.frequency > 20000:
        print("Error: Frequency must be between 0 and 20000 Hz")
        return

    if args.volume < 0 or args.volume > 1:
        print("Error: Volume must be between 0.0 and 1.0")
        return

    if args.duration <= 0:
        print("Error: Duration must be positive")
        return

    # Play test tone or notched white noise
    if args.test:
        play_test_tone(args.frequency, args.duration, args.volume)
    else:
        play_notched_white_noise(
            args.frequency, args.duration, args.volume, args.quality
        )


if __name__ == "__main__":
    main()
