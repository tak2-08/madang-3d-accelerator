# The MADANG film

A concept film of the improved version. There is no real product. The rack, the tray and the module cover are made up for the film, sized to fit the package, the power and the water connections of the model. The drawings are not to scale: thin layers are thickened so they can be seen.

| File | What it does |
|---|---|
| `film_data.py` | Runs the heat, water and token models in the folder above and saves the results in `film_data.npz` |
| `film_time.py` | The clock: camera, moving layers, water temperature |
| `film_scene.py` | Builds the scene and renders the frames with Blender's Python package |
| `film_overlay.py` | Adds the words, counters and charts, then writes the MP4 and the self-playing AVIF of the front page |
| `webp.py` | Makes a rougher copy for browsers that cannot show AVIF |

```
pip install bpy
python film_data.py
python film_scene.py frames 0 2304 1 8 .75
python film_overlay.py frames madang-film.mp4
python webp.py madang-film.mp4 madang-film.webp
```

The frames took about two and a half hours on four processor cores. An interrupted run picks up where it stopped. The words use the Inter font; point `FILM_FONTS` at its folder.

## Where the numbers come from

- **Water:** the flow counter runs from 1 to 5 L/min. The outlet temperature and the pressure come from the cooling model at each flow, with 40°C water going in.
- **Heat solver:** the map moves through the real steps of the solver as it settles. Five early steps where it swings wildly are left out, because on screen they only flash. The figures on the right are cells of the temperature map.
- **Load:** the core and memory temperatures climb in a straight line with load from the water temperature to the full-load result.
- **Language model:** the counters step through 1 to 64 users of a 70B model.
- **Water classes:** W17 to W45, each 5°C warmer at the chip than at the building supply. In the published design the memory slows down to stay at 85°C.

Moving dots show where water, heat and data go. Their number and speed are not measurements.
