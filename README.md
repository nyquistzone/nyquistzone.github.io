# NyquistZone

Source of https://nyquistzone.github.io: hands-on FPGA and RFSoC tutorials by Saqib Awan.

Pushing to `main` builds the site with GitHub Actions and publishes it on GitHub Pages.

## Preview locally

    pip install jinja2 beautifulsoup4
    python3 build.py --serve        # http://localhost:8000

## Layout

    content/site.json                   site name, links, platform tags
    content/series/rfsoc.json           the RFSoC series and its ten parts
    content/pages/about.html            About page
    content/tutorials/<slug>/           meta.json, body.html, img/, files/, extras.json (quizzes, insights)
    templates/  static/                 page templates, CSS, JS
    tools/import_hackster.py            import a Hackster project saved from the browser
    tools/extras_src.py                 source of every quiz and insight box; writes extras.json
    tools/import_t01.py                 import an RFSoC-series tutorial from its source HTML

## Add a Hackster project

Open the project on Hackster, press Ctrl+S and choose "Webpage, Complete", then:

    python3 tools/import_hackster.py "<saved page>.html" <slug> --platforms adrv9009,gnuradio

Hackster's code preview stops after 1000 lines; pass `--files <folder>` with the
original files if the importer warns about truncation.

## Quizzes and insight boxes

Edit `tools/extras_src.py` and run it. Each quiz or insight is placed at the end of
the section whose heading id is given in `after` (or `end`). In the source, the
first option of every question is the correct one; the script moves it.
