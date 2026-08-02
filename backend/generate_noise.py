"""Generate a more realistic office ambience WAV file."""
import numpy as np
import scipy.io.wavfile as wavfile
import os

def generate_office_ambience(filename="office_noise.wav", duration_secs=10, sample_rate=16000):
    num_samples = int(duration_secs * sample_rate)
    t = np.linspace(0, duration_secs, num_samples)

    # Layer 1: HVAC / air conditioning hum (brown noise, lowpassed)
    white = np.random.normal(0, 1, num_samples)
    brown = np.zeros_like(white)
    alpha = 0.03  # very low cutoff → deep hum
    for i in range(1, len(white)):
        brown[i] = alpha * white[i] + (1 - alpha) * brown[i - 1]

    # Layer 2: Electrical hum at 60Hz + harmonics (subtle)
    hum = 0.02 * np.sin(2 * np.pi * 60 * t) + 0.01 * np.sin(2 * np.pi * 120 * t)

    # Layer 3: Very faint keyboard/click sounds (random impulses)
    clicks = np.zeros(num_samples)
    click_times = np.random.choice(num_samples, size=int(duration_secs * 3), replace=False)
    for ct in click_times:
        click_len = min(400, num_samples - ct)
        click_env = np.exp(-np.arange(click_len) / 50.0)
        clicks[ct:ct + click_len] += np.random.normal(0, 0.03) * click_env

    # Layer 4: Distant murmur (filtered noise with slow amplitude modulation)
    murmur_noise = np.random.normal(0, 1, num_samples)
    murmur = np.zeros_like(murmur_noise)
    alpha_m = 0.08
    for i in range(1, len(murmur_noise)):
        murmur[i] = alpha_m * murmur_noise[i] + (1 - alpha_m) * murmur[i - 1]
    # Slow amplitude modulation (people talking in background, fading in/out)
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t)  # ~0.15 Hz wobble
    murmur = murmur * mod * 0.3

    # Mix all layers
    mixed = brown * 0.6 + hum + clicks + murmur
    
    # Normalize
    mixed = mixed / np.max(np.abs(mixed))
    audio_data = np.int16(mixed * 32767 * 0.4)  # 40% headroom

    os.makedirs("assets", exist_ok=True)
    wavfile.write(f"assets/{filename}", sample_rate, audio_data)
    print(f"Generated {filename} ({duration_secs}s, {sample_rate}Hz)")

if __name__ == "__main__":
    generate_office_ambience()
