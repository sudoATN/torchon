# Credits

*For Torchon 1.0 beta.*

Torchon's own code is under the [PolyForm Strict License 1.0.0](LICENSE): you can read it and use Torchon for free, but you may not republish it, sell it, or make your own version from it.

**Use at work is allowed too.** On top of that license, I, sudoATN, give everyone permission to use Torchon for free for any work purpose, commercial work included, whether you work alone or for a company. Every other term of the license stays the same.

Everything credited below keeps its own license, and Torchon's license does not restrict it.

Torchon stands on the work below. Nothing listed here is stored in this repository, except the word index, the images and the line of shader code described below: `installer.py` downloads each item from its publisher (the dictionaries from this project's Releases).

## Data

**Dictionaries** (`en.db`, `fr.db`). Built with `dictionnaire/construire.py` from [Wiktionary](https://www.wiktionary.org/), written by its contributors, using the machine-readable extracts of [kaikki.org](https://kaikki.org/) (Tatu Ylonen, [wiktextract](https://github.com/tatuylonen/wiktextract)). Changes made: only French and English entries kept, proper nouns removed, three senses at most per entry, definitions shortened, registers (slang, familiar...) normalised. Extracted on 25 December 2026.
Wiktionary text is available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and the GFDL. **The two dictionary files are therefore distributed under CC BY-SA 4.0, not under Torchon's own license.** Wiktionary records words as people use them, insults and slurs included, so these files and the word index (`cerveau/couverture.db`) contain some. Torchon only uses these files to understand your message and to check the rewritten text.

**Word index** (`cerveau/couverture.db`, `cerveau/couverture.en.bloom`, `cerveau/couverture.fr.bloom`). Built with `dictionnaire/couverture_construire.py` from the two dictionaries above: word forms, one-word synonyms, and a compact list of existing words. These three files are stored in this repository and are distributed under CC BY-SA 4.0, not under Torchon's own license.

## Images

**Ice look** (`appli/glace_photo.webp`, `appli/glace_profondeur.webp`). Photo « [Пузыри воздуха в байкальском льду](https://commons.wikimedia.org/wiki/File:Пузыри_воздуха_в_байкальском_льду.jpg) » (air bubbles in Baikal ice) by Anastasiia Starikova, from Wikimedia Commons, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes made: cropped, colour graded, and converted to WebP; the second file is a depth map made from the photo. At run time the window relights the photo. The screenshot in the README (`images/torchon.jpg`) shows it too. These two files stay under CC BY 4.0, not under Torchon's own license. The author does not endorse Torchon.

**README pictures** (`images/*.webp`). Made from the same photo by Anastasiia Starikova, they stay under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) too, not under Torchon's own license. Changes made: cropped, colour graded, text added. In `images/scene_*.webp`, a recording of the Torchon window sits on the ice. The one exception is the small chrome drop, `images/heinia.webp`: it is not made from the photo and is under Torchon's own license, like the code.

**Lettering.** The text in these pictures is set in [Inter](https://github.com/rsms/inter), by Rasmus Andersson and the Inter project authors, under the [SIL Open Font License 1.1](https://openfontlicense.org/). The font file itself is not in this repository.

## A line of shader code

The noise function `h` in `appli/page.html` (it appears twice) is "Hash without Sine" by David Hoskins ([Shadertoy](https://www.shadertoy.com/view/4djSRW)), with shorter names. It stays under its own license:

> MIT License
>
> Copyright (c) 2014 David Hoskins.
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Models

| Model | Made by | Version used | License |
|---|---|---|---|
| [Gemma 4 E4B](https://huggingface.co/google/gemma-4-E4B-it) | Google DeepMind | [`gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf`](https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF) and its drafter `mtp-gemma-4-E4B-it-Q4_0.gguf`, quantised by Unsloth | [Apache 2.0](https://ai.google.dev/gemma/docs/gemma_4_license) |
| [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) | Google DeepMind | [`gemma-4-E2B-it-qat-UD-Q4_K_XL.gguf`](https://huggingface.co/unsloth/gemma-4-E2B-it-qat-GGUF) and its drafter `mtp-gemma-4-E2B-it-Q4_0.gguf`, quantised by Unsloth | [Apache 2.0](https://ai.google.dev/gemma/docs/gemma_4_license) |
| [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) | NVIDIA | [int8 ONNX conversion](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx) by istupakov | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

On first use, Torchon saves a locally optimised copy of the Parakeet files on your PC; the model itself is unchanged.

## Engine

- [llama.cpp](https://github.com/ggml-org/llama.cpp), MIT, the ggml authors. It runs the language model.
- [Ollama](https://github.com/ollama/ollama) v0.40.25, MIT. Torchon uses the `llama-server` build that Ollama ships and signs for Windows. The Ollama application itself is not installed. Its license files are copied next to the engine. The same package brings the [LLVM](https://llvm.org/) runtimes (`libc++`, `libomp`, `libunwind`), Apache 2.0 with LLVM Exceptions, and [mingw-w64](https://www.mingw-w64.org/) `libwinpthread`, MIT.

## Python libraries

| Library | License |
|---|---|
| [pywebview](https://github.com/r0x0r/pywebview) | BSD 3-Clause |
| [onnx-asr](https://github.com/istupakov/onnx-asr) | MIT |
| [onnxruntime](https://github.com/microsoft/onnxruntime) | MIT |
| [NumPy](https://numpy.org/) | BSD 3-Clause and others |
| [Pillow](https://python-pillow.github.io/) | MIT-CMU |
| [pythonnet](https://github.com/pythonnet/pythonnet), [clr_loader](https://github.com/pythonnet/clr-loader), [bottle](https://bottlepy.org/) | MIT |
| [proxy_tools](https://pypi.org/project/proxy_tools/), by Armin Ronacher, adapted by Jonathan Tushman | BSD |
| [cffi](https://cffi.readthedocs.io/) | MIT-0 |
| [pycparser](https://github.com/eliben/pycparser), [protobuf](https://github.com/protocolbuffers/protobuf) | BSD 3-Clause |
| [flatbuffers](https://github.com/google/flatbuffers) | Apache 2.0 |
| [packaging](https://github.com/pypa/packaging) | Apache 2.0 or BSD 2-Clause |
| [typing_extensions](https://github.com/python/typing_extensions) | PSF 2.0 |

Product names belong to their owners. Torchon is not affiliated with or endorsed by any of them.
