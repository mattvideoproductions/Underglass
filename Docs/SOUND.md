# Sound (lane/sound)

Every contact is synthesised live from what is happening. No person has heard any of it yet.

## Pieces
| File | What it is |
|---|---|
| `Source/Underglass/Voice/` | the synthesiser, no Unreal headers: modal bodies, force pulses, noise, bubbles, loops, the gel's own voice, 3 convolution spaces, limiter |
| `Source/Underglass/Voice_.h/.cpp` | watches the game (jelly body, physics hits, rolling props, animals, water) and writes the event log |
| `Source/Underglass/Sound_.h/.cpp` | the doors other code calls |
| `Tools/voice_render/` | plays an event log through the same synthesiser into a WAV (`bash Tools/voice_render/build.sh`) |
| `Tools/audio/wave2_bank.py` | packs sixteen slime effects from Pixabay into `wave2_bank.bin` (a wet layer under splats) |
| `Tools/audio/wave2_video.py` | bot take + log -> mp4 with sound |
| `Tools/check_audio_w2.py` | the gate |

## For other lanes
    UGSound(this,"chime_3",Where,Strength);                        // Strength 0..1.5: soft is darker, not only quieter
    UGContact(this,"wood",Where,ClosingSpeed,MassKg,RadiusUU);     // a blow you measured yourself
    UGVoiceLoop(this,"pulley_loop",GetUniqueID(),Where,Level,Rate); // call every tick while true
Physics props and any simulating static-mesh actor already sound on their own: do not add calls for their hits.
Names are lower-cased; `frost_clink`, `splat_soft`, `ui_back`, `dew`, numbered names (`grab_2`) and unknown `break_*` map to a near family in `Voice_.cpp`. `bee_buzz` is silent on purpose (her hum is a loop). `peel` is limited to about 8 a second.
Any other name not in the table (bottom of `Recipes.cpp`) logs `sound: missing family X`.
A `_loop` family passed to `UGSound` once lasts about 2 s; repeated calls keep it going.

## Listening point
Camera orientation, position 60% of the way from the camera to the jelly. Full level inside 300 uu, gone by 4500.

## Bot words
`soundstart`, `soundstop` (marks the take), `soundprobe 1` (renders through the Unreal wrapper with no device), `soundreport`, read `sounds`.
