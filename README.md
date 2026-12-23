# coparents-calendars

Official school holidays and public holidays for most of Europe and Latin America, in one JSON file:

**https://goldmacaw.github.io/coparents-calendars/calendars.json**

The file is rebuilt every Monday. It contains dates only: no personal data, no tracking. Compulsory schools only.

## Sources and licences

| Data | Source | Licence |
|---|---|---|
| Most cantons, and Madeira (`manual.tsv`) | Read by hand on the official page linked for each region | Facts, with a link to the page |
| Other school holidays, public holidays | [OpenHolidays API](https://www.openholidaysapi.org) | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| France | [Ministère de l’Éducation nationale](https://data.education.gouv.fr/explore/dataset/fr-en-calendrier-scolaire/) | [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) |
| Italy (`manual.tsv`, `public.tsv`) | [Ministero dell’Istruzione e del Merito](https://www.mim.gov.it/note-legali) | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| United Kingdom: bank holidays, Wales, Northern Ireland | [GOV.UK](https://www.gov.uk/bank-holidays), [Welsh Government](https://www.gov.wales/copyright-statement), [Department of Education](https://www.education-ni.gov.uk/articles/crown-copyright-education). Contains public sector information licensed under the Open Government Licence v3.0. | [OGL v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |
| Spain, public holidays 2027 | Fuente: Agencia Estatal Boletín Oficial del Estado, [www.boe.es](https://www.boe.es) | Free reuse, source cited |
| Spain, school holidays | Andalucía (Información obtenida del Portal de la Junta de Andalucía), Canarias, Castilla-La Mancha, Castilla y León, Cataluña, Galicia, La Rioja, Melilla: official texts, source of each region in the file | Reuse allowed by each legal notice |
| Austria | Quelle: RIS, Bundeskanzleramt Österreich (Schulzeitgesetz § 2 and ordinances) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Luxembourg | Source : Legilux, règlement grand-ducal du 3 juin 2026 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Netherlands | [Rijksoverheid](https://www.rijksoverheid.nl/service/copyright) | CC0 |
| Belgium, Dutch-speaking schools | [Vlaamse overheid](https://www.vlaanderen.be/en/about-vlaanderenbe/disclaimer); public holidays: SPF Emploi | Free reuse |
| Estonia, Latvia, Lithuania, Czechia, Hungary, Croatia, Slovenia, Romania, Bulgaria, Serbia, Montenegro, North Macedonia, Albania, Greece | Official journals and ministries, linked for each region in the file | Official texts, excluded from copyright by each country’s law |
| Poland | Źródło: [gov.pl](https://www.gov.pl/web/edukacja) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Ireland | Source: Department of Education, Ireland; public holidays © Houses of the Oireachtas | [Re-use of PSI](https://www.gov.ie/en/department-of-education/organisation-information/re-use-of-public-sector-information-in-the-department-of-education/), [CC BY 4.0](https://www.oireachtas.ie/en/copyright-and-reuse/) |
| Denmark, Norway, Sweden, Iceland, Slovakia: public holidays | Retsinformation, Lovdata, Riksdagen, Alþingi, Slov-Lex | Official texts, excluded from copyright |
| Finland: public holidays | [Finlex](https://www.finlex.fi) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Mexico, Dominican Republic, Venezuela, Ecuador, Costa Rica, Peru, Uruguay, Chile, Colombia (Bogotá) | Official journals and ministries, linked for each region | Official texts, excluded from copyright by each country’s law |
| Argentina: public holidays | Fuente: [argentina.gob.ar](https://www.argentina.gob.ar) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Brazil, Guatemala, Honduras, Nicaragua, El Salvador, Panama, Paraguay: public holidays | Laws of each country, linked for each country | Official texts, excluded from copyright |
| Postcodes | [OpenPLZ API](https://www.openplzapi.org) (OpenStreetMap contributors), swisstopo | ODbL 1.0 and swisstopo open data |

The resulting database (`site/calendars.json` and the `.tsv` files) is made available under the **Open Database License (ODbL) 1.0**.

## What to expect

- Dates are written exactly as published, first and last day included.
- A missing date stays missing. `local` lists the holidays each municipality sets by itself, `indicative` marks dates it may change.
- No official school calendar was found for the Azores: only public holidays are listed. Same for England and Scotland, where each
  local authority or school sets its dates, and for the Spanish regions whose reuse terms are not confirmed.
- Belgium: French- and German-speaking schools have public holidays only (reuse terms). In Brussels the calendar depends on the
  school's language. Netherlands: autumn and February dates are advisory (`indicative`).
- Italy and Spain: summer 2027 is listed as `missing` until the next school year is published. Basilicata: Christmas is missing.
- Nordic countries, Slovakia, Argentina, Brazil, Colombia outside Bogotá, six Chilean regions and Central America: public
  holidays only, as each municipality, province or school sets its dates, or as reuse is not confirmed.
- Where the end of the summer or of the school year is not published yet (Hungary, Croatia, Albania, Ireland, Mexico,
  Peru, Chile and others), it is listed as `missing`. Lithuania: Christmas is missing. Czechia: the autumn break is missing.
- Iceland and Guatemala: 24 and 31 December are public holidays in the afternoon only.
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
