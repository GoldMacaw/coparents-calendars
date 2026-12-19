# coparents-calendars

Official school holidays and public holidays for Switzerland, Germany, France and Portugal, in one JSON file:

**https://goldmacaw.github.io/coparents-calendars/calendars.json**

The file is rebuilt every Monday. It contains dates only: no personal data, no tracking. Compulsory schools only.

## Sources and licences

| Data | Source | Licence |
|---|---|---|
| Most cantons, and Madeira (`manual.tsv`) | Read by hand on the official page linked for each region | Facts, with a link to the page |
| Other school holidays, public holidays | [OpenHolidays API](https://www.openholidaysapi.org) | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| France | [Ministère de l’Éducation nationale](https://data.education.gouv.fr/explore/dataset/fr-en-calendrier-scolaire/) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) |
| Postcodes | [OpenPLZ API](https://www.openplzapi.org) (OpenStreetMap contributors), swisstopo | ODbL 1.0 and swisstopo open data |

The resulting database (`site/calendars.json` and the `.tsv` files) is made available under the **Open Database License (ODbL) 1.0**.

## What to expect

- Dates are written exactly as published, first and last day included.
- A missing date stays missing. `local` lists the holidays each municipality sets by itself, `indicative` marks dates it may change.
- No official school calendar was found for the Azores: only public holidays are listed.
- **If in doubt, the school is right.** Corrections are welcome as issues, with a link to the official page.

## Checks

A build is refused when a holiday is missing, overlaps another or has no translation, when a region disappears, or when a source suddenly loses
more than a fifth of its future dates. The previous file then stays online.

```sh
python3 -m unittest test_calendars
python3 calendars.py fetch raw
python3 calendars.py build raw site/calendars.json
```

Python 3.9 or later, standard library only.
