# How the horn's curves were digitized

One-off scripts, kept as the record behind `data/datasheets/benoit_chick_2006_*.csv` and
`dell_2010_*.csv` (their provenance files name them). They read a PDF page's vector paths
(pymupdf: `uv sync --extra digitize`), so the points are the plotted data.

```sh
python pdfvec.py <paper.pdf> <page> page.json      # the page's paths and text
python benoit_axes.py page4.json                   # Fig. 1's ticks
python benoit_extract.py page4.json bore.csv       # Fig. 1: the bore
python benoit_imp.py page6.json runs.json          # Figs. 3-4: the curves' runs by dash length
python benoit_imp2.py runs.json outdir             # ... to (Hz, MOhm)
python save_imp.py outdir data/datasheets          # ... under their legend names
python dell_extract.py page3.json outdir           # Dell 2010, Figs. 4-5 (dell_cal.json)
```
