#!/usr/bin/env python3
"""Vacances scolaires et jours fériés officiels. Bibliothèque standard seulement.

  calendars.py fetch <dossier>           télécharge les données ouvertes (OpenHolidays, Éducation nationale)
  calendars.py build <dossier> <sortie>  assemble, vérifie et écrit le fichier unique lu par l'app
  calendars.py check <fichier>           vérifie un fichier déjà écrit
  calendars.py postcodes <ch.csv> <de.csv>  refait postcodes.tsv (rare)

regions.tsv    une ligne par région : source, lien officiel, périodes fixées par les communes, noms
manual.tsv     dates relevées à la main sur les pages officielles. Une région présente ici ne lit pas OpenHolidays
public.tsv     jours fériés relevés à la main (Italie, Royaume-Uni, Espagne) : identifiant de names.tsv ou nom d'origine
names.tsv      noms des jours fériés en six langues
corrections.tsv  erreurs constatées dans une source ouverte
"""
import csv, datetime, json, pathlib, re, sys, urllib.request, zoneinfo

HERE = pathlib.Path(__file__).resolve().parent
LANGUAGES = ["en", "fr", "de", "it", "es", "pt-PT"]
COUNTRIES = ["CH", "DE", "FR", "PT"]  # lus chez OpenHolidays
MANUAL_COUNTRIES = ["AT", "BE", "ES", "GB", "IT", "LU", "NL"]  # relevés à la main : manual.tsv et public.tsv
# Pays où les vacances d'automne sont la règle ; ailleurs seuls Noël et l'été sont attendus.
AUTUMN = ["AT", "BE", "CH", "DE", "FR", "GB", "LU", "NL", "PT"]
# Année scolaire de mars à décembre : ni Noël ni été au milieu, les vacances de fin d'année commencent fin novembre.
CALENDAR_YEAR = ["CL", "CO", "CR", "PE", "UY"]
# Vacances d'hiver autour du Nouvel An et du Noël orthodoxe (7 janvier), parfois tout janvier.
ORTHODOX = ["ME", "MK", "RS"]
# Pays où une courte pause (deux ou trois jours) porte le nom d'une période de vacances.
SHORT_BREAKS = ["BG", "DE", "GB", "IE", "RS"]
# Pays dont aucune liste officielle de jours fériés n'a pu être réutilisée.
NO_PUBLIC_HOLIDAYS = ["AL", "ME", "MK"]
KINDS = ["autumn", "christmas", "winter", "carnival", "easter", "spring", "ascension", "pentecost", "summer", "break", "day"]
START = datetime.date(2026, 8, 1)
SCHEMA = 1
OPEN_HOLIDAYS = "https://openholidaysapi.org"
FRANCE = ("https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-calendrier-scolaire/exports/json"
          "?where=end_date%3E%3Ddate%272026-08-01%27")
SOURCES = [
    {"id": "official", "name": "Official pages of each canton or region", "url": "", "licence": ""},
    {"id": "openholidays", "name": "OpenHolidays API", "url": "https://www.openholidaysapi.org", "licence": "ODbL 1.0"},
    {"id": "education", "name": "Ministère de l’Éducation nationale", "url": "https://data.education.gouv.fr", "licence": "Licence Ouverte 2.0"},
    {"id": "mim", "name": "Fonte: Ministero dell’Istruzione e del Merito", "url": "https://www.mim.gov.it", "licence": "CC BY 3.0"},
    {"id": "ogl", "name": "GOV.UK, Welsh Government, Department of Education (Northern Ireland)", "url": "https://www.gov.uk/bank-holidays",
     "licence": "Contains public sector information licensed under the Open Government Licence v3.0."},
    {"id": "boe", "name": "Fuente: Agencia Estatal Boletín Oficial del Estado", "url": "https://www.boe.es", "licence": "Días festivos 2027"},
    {"id": "es-an", "name": "Información obtenida del Portal de la Junta de Andalucía", "url": "https://www.juntadeandalucia.es", "licence": "CC BY 3.0"},
    {"id": "es-cl", "name": "Junta de Castilla y León, calendario escolar 2026-2027", "url": "https://www.educa.jcyl.es", "licence": "CC BY 4.0"},
    {"id": "es-ga", "name": "Fonte: Xunta de Galicia, calendario escolar 2026-2027", "url": "https://www.xunta.gal", "licence": ""},
    {"id": "es-ct", "name": "Font: Generalitat de Catalunya, Ordre EDF/66/2026", "url": "https://educacio.gencat.cat", "licence": ""},
    {"id": "es-cm", "name": "Fuente: Junta de Comunidades de Castilla-La Mancha, DOCM 3 de junio de 2026", "url": "https://docm.jccm.es", "licence": ""},
    {"id": "es-cn", "name": "Fuente: Gobierno de Canarias, BOC 2026/061", "url": "https://www.gobiernodecanarias.org", "licence": ""},
    {"id": "es-ri", "name": "Fuente: Gobierno de La Rioja, Resolución 34/2026, BOR 16 de abril de 2026", "url": "https://web.larioja.org", "licence": ""},
    {"id": "es-ml", "name": "Fuente: Ministerio de Educación, Formación Profesional y Deportes, calendario escolar de Melilla 2026-2027",
     "url": "https://www.educacionfpydeportes.gob.es", "licence": ""},
    {"id": "ris", "name": "Quelle: RIS, Bundeskanzleramt Österreich", "url": "https://www.ris.bka.gv.at", "licence": "CC BY 4.0"},
    {"id": "legilux", "name": "Source : Legilux", "url": "https://legilux.public.lu", "licence": "CC BY 4.0"},
    {"id": "rijksoverheid", "name": "Rijksoverheid", "url": "https://www.rijksoverheid.nl", "licence": "CC0"},
    {"id": "be-vlg", "name": "Vlaamse overheid, vlaanderen.be", "url": "https://www.vlaanderen.be", "licence": ""},
    {"id": "be", "name": "SPF Emploi, Travail et Concertation sociale, jours fériés", "url": "https://emploi.belgique.be", "licence": ""},
    # Reste de l'Europe et Amérique latine : textes officiels, que la loi de chaque pays exclut du droit d'auteur,
    # sauf mention d'une licence.
    {"id": "ee", "name": "Riigi Teataja", "url": "https://www.riigiteataja.ee", "licence": ""},
    {"id": "lv", "name": "Latvijas Vēstnesis, likumi.lv", "url": "https://likumi.lv", "licence": ""},
    {"id": "lt", "name": "Lietuvos Respublikos švietimo, mokslo ir sporto ministerija; Darbo kodeksas", "url": "https://www.e-tar.lt", "licence": ""},
    {"id": "pl", "name": "Źródło: gov.pl", "url": "https://www.gov.pl/web/edukacja", "licence": "CC BY-SA 4.0"},
    {"id": "cz", "name": "Sbírka zákonů, e-Sbírka", "url": "https://e-sbirka.gov.cz", "licence": ""},
    {"id": "hu", "name": "Nemzeti Jogszabálytár", "url": "https://njt.jog.gov.hu", "licence": ""},
    {"id": "hr", "name": "Narodne novine", "url": "https://narodne-novine.nn.hr", "licence": ""},
    {"id": "si", "name": "Republika Slovenija, gov.si", "url": "https://www.gov.si", "licence": ""},
    {"id": "ro", "name": "Ministerul Educației, Ordinul 3194/2026; Codul muncii", "url": "https://www.edu.ro", "licence": ""},
    {"id": "bg", "name": "Министерство на образованието и науката; Кодекс на труда", "url": "https://www.mon.bg", "licence": ""},
    {"id": "rs", "name": "Министарство просвете; Закон о државним и другим празницима", "url": "https://prosveta.gov.rs", "licence": ""},
    {"id": "me", "name": "Službeni list Crne Gore", "url": "https://www.sluzbenilist.me", "licence": ""},
    {"id": "mk", "name": "Министерство за образование и наука", "url": "https://mon.gov.mk", "licence": ""},
    {"id": "al", "name": "Ministria e Arsimit dhe Sportit", "url": "https://arsimi.gov.al", "licence": ""},
    {"id": "gr", "name": "Ελληνική Δημοκρατία, Π.Δ. 79/2017 και ν. 4808/2021", "url": "https://ypergasias.gov.gr", "licence": ""},
    {"id": "ie", "name": "Source: Department of Education, Ireland", "url": "https://www.gov.ie/en/department-of-education/",
     "licence": "Re-use of Public Sector Information"},
    {"id": "oireachtas", "name": "Public holidays in Ireland: © Houses of the Oireachtas", "url": "https://www.oireachtas.ie",
     "licence": "CC BY 4.0"},
    {"id": "dk", "name": "Retsinformation", "url": "https://www.retsinformation.dk", "licence": ""},
    {"id": "no", "name": "Lovdata", "url": "https://lovdata.no", "licence": ""},
    {"id": "se", "name": "Sveriges riksdag, Svensk författningssamling", "url": "https://www.riksdagen.se", "licence": ""},
    {"id": "finlex", "name": "Finlex", "url": "https://www.finlex.fi", "licence": "CC BY 4.0"},
    {"id": "is", "name": "Alþingi, lagasafn", "url": "https://www.althingi.is", "licence": ""},
    {"id": "sk", "name": "Slov-Lex", "url": "https://www.slov-lex.sk", "licence": ""},
    {"id": "mx", "name": "Diario Oficial de la Federación", "url": "https://dof.gob.mx", "licence": ""},
    {"id": "do", "name": "Ministerio de Educación de la República Dominicana", "url": "https://ministeriodeeducacion.gob.do", "licence": ""},
    {"id": "ve", "name": "Ministerio del Poder Popular para la Educación", "url": "https://www.mppe.gob.ve", "licence": ""},
    {"id": "ec", "name": "Ministerio de Educación del Ecuador; Código del Trabajo", "url": "https://educacion.gob.ec", "licence": ""},
    {"id": "cr", "name": "Ministerio de Educación Pública de Costa Rica", "url": "https://www.mep.go.cr", "licence": ""},
    {"id": "pe", "name": "Ministerio de Educación del Perú; El Peruano", "url": "https://www.gob.pe/minedu", "licence": ""},
    {"id": "uy", "name": "ANEP; IMPO, Uruguay", "url": "https://www.impo.com.uy", "licence": ""},
    {"id": "cl", "name": "Ministerio de Educación de Chile; Biblioteca del Congreso Nacional", "url": "https://www.mineduc.cl", "licence": ""},
    {"id": "co", "name": "Secretaría de Educación de Bogotá; Función Pública", "url": "https://www.educacionbogota.edu.co", "licence": ""},
    {"id": "ar", "name": "Fuente: argentina.gob.ar", "url": "https://www.argentina.gob.ar", "licence": "CC BY 4.0"},
    {"id": "br", "name": "Presidência da República, Planalto", "url": "https://www.planalto.gov.br", "licence": ""},
    {"id": "gt", "name": "Congreso de la República de Guatemala", "url": "https://www.congreso.gob.gt", "licence": ""},
    {"id": "hn", "name": "Congreso Nacional de Honduras", "url": "https://www.congresonacional.hn", "licence": ""},
    {"id": "ni", "name": "Asamblea Nacional de Nicaragua", "url": "https://www.asamblea.gob.ni", "licence": ""},
    {"id": "sv", "name": "Asamblea Legislativa de El Salvador", "url": "https://www.asamblea.gob.sv", "licence": ""},
    {"id": "pa", "name": "Asamblea Nacional de Panamá", "url": "https://www.asamblea.gob.pa", "licence": ""},
    {"id": "py", "name": "Congreso Nacional del Paraguay", "url": "https://www.congreso.gov.py", "licence": ""},
    {"id": "postcodes", "name": "OpenPLZ API (OpenStreetMap), swisstopo", "url": "https://www.openplzapi.org", "licence": "ODbL 1.0"},
]


class Invalid(Exception):
    """Le fichier produit ne doit pas être publié."""


def table(name):
    with open(HERE / name, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE))


def listed(text):
    return [item for item in (text or "").split(",") if item]


# Collecte

def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "coparents-calendars", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


def fetch(folder, today):
    folder.mkdir(parents=True, exist_ok=True)
    for country in COUNTRIES:
        for kind, endpoint in (("school", "SchoolHolidays"), ("public", "PublicHolidays")):
            if (country, kind) == ("FR", "school"):
                continue
            found, start = {}, START
            # Le service refuse plus de trois ans à la fois.
            while start < today + datetime.timedelta(days=3 * 365):
                end = start + datetime.timedelta(days=2 * 365)
                for item in download(f"{OPEN_HOLIDAYS}/{endpoint}?countryIsoCode={country}&validFrom={start}&validTo={end}"):
                    found[item["id"]] = item
                start = end + datetime.timedelta(days=1)
            write(folder / f"{country}-{kind}.json", list(found.values()))
    write(folder / "FR-school.json", download(FRANCE))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


# Lecture des sources

def english(item):
    names = {name["language"]: name["text"] for name in item["name"]}
    return names.get("EN") or next(iter(names.values()))


def kind_of(name):
    """Type commun d'une période. `None` : à ignorer, car ce n'est pas une période de congé."""
    text = name.lower()
    if text in ("easter", "start of the school year", "end of lessons"):
        return None  # « Easter » seul : le week-end de Pâques, déjà dans les jours fériés.
    for word, kind in (("autumn", "autumn"), ("christmas", "christmas"), ("summer", "summer"), ("ascension", "ascension"),
                       ("pentecost", "pentecost"), ("whitsun", "pentecost"), ("easter", "easter"), ("spring", "spring"),
                       ("carnival", "carnival"), ("winter", "winter"), ("sport", "winter"), ("february", "winter"),
                       ("mid-year", "winter"), ("additional", "day"), ("variable", "day"), ("day off", "day"),
                       ("school free", "day"), ("bridge", "day"), ("holiday", "day"), ("reformation", "day"),
                       ("repentance", "day"), ("maundy", "day"), ("day before", "day"), ("days after", "day")):
        if word in text:
            return kind
    raise Invalid(f"période inconnue « {name} »")


FRENCH_KINDS = {
    "Vacances de la Toussaint": "autumn", "Vacances de Noël": "christmas", "Vacances d'Hiver": "winter",
    "Vacances de Printemps": "spring", "Vacances d'Été": "summer", "Grandes Vacances": "summer",
    "Vacances d'Été austral": "summer", "Pont de l'Ascension": "ascension", "Vacances de Pâques": "easter",
    "Vacances de Carnaval": "carnival", "Vacances de Février": "winter",
}


def open_periods(items, selector):
    """Périodes d'OpenHolidays pour « CH-AI,CH-AI-AP » ou « DE-SH;variant=Inseln »."""
    codes, _, variant = selector.partition(";variant=")
    codes = codes.split(",")
    periods, special = [], []
    for item in items:
        places = [place["code"] for place in item.get("subdivisions") or []]
        if not (set(places) & set(codes) if "-" in codes[0] else not places):
            continue
        # Écoles professionnelles et gymnases : hors de l'école obligatoire.
        groups = [group["code"].rsplit("-", 1)[-1] for group in item.get("groups") or []]
        if groups and not set(groups) & {"VS", "ABS"}:
            continue
        kind = kind_of(english(item))
        comment = " ".join(text["text"] for text in item.get("comment") or [])
        if kind is None or (comment and not (variant and variant in comment)):
            continue
        (special if comment else periods).append((kind, item["startDate"], item["endDate"]))
    # Une variante remplace les périodes du même type qui la chevauchent.
    return special + [p for p in periods if not any(p[0] == s[0] and p[1] <= s[2] and s[1] <= p[2] for s in special)]


def french_periods(items, zone):
    paris = zoneinfo.ZoneInfo("Europe/Paris")
    day = lambda text: datetime.datetime.fromisoformat(text).astimezone(paris).date()
    periods = []
    for item in items:
        if item["zones"] != zone or item["population"] not in ("-", "Élèves", "Élèves du premier degré"):
            continue
        name = item["description"]
        if name.startswith("Début") or name == "Abolition de l’esclavage":
            continue  # Un début sans fin ne donne pas de période ; un jour férié vient de l'autre fichier.
        kind = FRENCH_KINDS.get(name) or ("break" if name.startswith("Vacances ") else "day" if name == "Mi-carême" else None)
        if kind is None:
            raise Invalid(f"période inconnue « {name} »")
        start, back = day(item["start_date"]), day(item["end_date"])
        # La date de fin officielle est le jour de la reprise.
        end = max(start, back - datetime.timedelta(days=1))
        periods.append((kind, str(start), str(end)))
    return periods


def manual_days(rows, codes, names):
    """Jours fériés relevés à la main. Un code plus précis que la région (une île des Canaries) ne vaut que pour une partie."""
    days = {}
    if not codes:
        return []  # Albanie, Macédoine du Nord, Monténégro : aucune liste officielle réutilisable
    for row in rows:
        place = row["region"]
        own = place in codes
        partial = place.startswith(codes[-1] + "-")  # « ES,ES-CN » : seules les îles des Canaries comptent
        if not own and not partial:
            continue
        identifier = row["name"] if row["name"] in names.values() else names.get(row["name"])
        if identifier is None:
            raise Invalid(f"jour férié inconnu « {row['name']} » ({place})")
        # « pm » : férié l'après-midi seulement (24 et 31 décembre en Islande et au Guatemala).
        mark = 2 if not own else 1 if row.get("part") == "pm" else 0
        days[(row["date"], identifier)] = min(mark, days.get((row["date"], identifier), 2))
    return [[day, identifier, mark] for (day, identifier), mark in sorted(days.items())]


def public_days(items, codes, names, country, corrections):
    """Jours fériés d'une région : [jour, nom, marque]. Marque 1 : après-midi seulement ; 2 : une partie de la région."""
    days = {}
    for item in items:
        name = english(item)
        if item["type"] == "Optional" and name not in ("Carnival", "Berchtold's Day"):
            continue  # Fêtes municipales : la famille ajoute la sienne.
        places = [place["code"] for place in item.get("subdivisions") or []]
        own = not places or bool(set(places) & set(codes))
        # Un district a trois segments (CH-AG-BG) ; une commune en a quatre et ne suffit pas.
        partial = any(place.startswith(codes[-1] + "-") and place.count("-") == 2 for place in places) and country != "FR"
        if not own and not partial:
            continue
        identifier = names.get(name) or names.get(f"{name}@{country}")
        if identifier is None:
            raise Invalid(f"jour férié inconnu « {name} » ({country})")
        day = corrections.get((country, name, item["startDate"]), item["startDate"])
        mark = 2 if not own else 1 if item["temporalScope"] == "HalfDay" else 0
        days[(day, identifier)] = min(mark, days.get((day, identifier), 2))
    return [[day, identifier, mark] for (day, identifier), mark in sorted(days.items())]


# Assemblage

def build(folder, today, previous=None):
    raw = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}
    manual = {}
    for row in table("manual.tsv"):
        manual.setdefault(row["region"], []).append((row["kind"], row["start"], row["end"]))
    names, labels = {}, {}
    for row in table("names.tsv"):
        labels[row["id"]] = {language: row[language] for language in LANGUAGES}
        for source in row["source"].split("|"):
            names[source] = row["id"]
    public = table("public.tsv")
    corrections = {(r["country"], r["source_name"], r["wrong"]): r["right"] for r in table("corrections.tsv")}
    regions, used = [], set()
    for row in table("regions.tsv"):
        code, country = row["code"], row["code"][:2]
        origin, _, selector = row["source"].partition(":")
        if origin == "manual":
            # « manual:mim » : la source à citer ; une région sans calendrier publié n'a que ses jours fériés.
            periods, source, checked = manual.pop(code, []), selector or "official", row["checked"]
        elif origin == "oh":
            periods, source, checked = open_periods(raw[f"{country}-school"], selector), "openholidays", str(today)
        elif origin == "fr":
            periods, source, checked = french_periods(raw["FR-school"], selector), "education", str(today)
        else:
            periods, source, checked = [], "official", row["checked"]
        # L'Argovie appelle « vacances d'hiver » celles de Noël.
        periods = [("christmas" if kind == "winter" and start <= f"{start[:4]}-12-31" <= end else kind, start, end)
                   for kind, start, end in periods]
        # Un jour isolé (pont, rattrapage) n'est pas une période de vacances à partager.
        periods = sorted({(start, end, "day" if start == end else kind) for kind, start, end in periods if end >= str(START)})
        if country in COUNTRIES:
            days = public_days(raw[f"{country}-public"], listed(row["public"]), names, country, corrections)
        else:
            days = manual_days(public, listed(row["public"]), names)
        used |= {day[1] for day in days}
        region = {"code": code, "names": {language: row[language] for language in LANGUAGES}, "source": source,
                  "url": row["url"], "checked": checked, "local": listed(row["local"]), "missing": listed(row["missing"]),
                  "indicative": bool(row["indicative"]), "periods": [[k, s, e] for s, e, k in periods], "days": days}
        regions.append(region)
    if manual:
        raise Invalid(f"manual.tsv : régions inconnues {sorted(manual)}")
    result = {"schema": SCHEMA, "generated": str(today), "sources": SOURCES,
              "names": {key: labels[key] for key in sorted(used)}, "regions": regions,
              "postcodes": [[r["country"], r["first"], r["last"], listed(r["regions"])] for r in table("postcodes.tsv")]}
    problems = check(result) + (regressions(previous, result, today) if previous else [])
    if problems:
        raise Invalid("\n".join(problems))
    return result


def check(data):
    """Erreurs qui interdisent la publication."""
    problems, codes = [], [region["code"] for region in data["regions"]]
    if data["schema"] != SCHEMA:
        problems.append(f"schéma {data['schema']}")
    problems += [f"{code} : en double" for code in sorted({c for c in codes if codes.count(c) > 1})]
    known = {source["id"] for source in data["sources"]}
    for region in data["regions"]:
        code, last = region["code"], None
        if region["source"] not in known:
            problems.append(f"{code} : source inconnue « {region['source']} »")
        waived = set(region["local"]) | set(region["missing"])
        problems += [f"{code} : nom manquant en {l}" for l in LANGUAGES if not region["names"].get(l)]
        for kind, start, end in region["periods"]:
            length = (datetime.date.fromisoformat(end) - datetime.date.fromisoformat(start)).days + 1
            if kind not in KINDS or not 1 <= length <= 110:
                problems.append(f"{code} : {kind} {start} {end} ({length} jours)")
            if kind in ("autumn", "christmas", "easter", "spring", "summer", "winter") and length < 4 and not (
                    kind == "easter" and length == 4) and code[:2] not in SHORT_BREAKS and not (kind == "winter" and length >= 3):
                problems.append(f"{code} : {kind} {start} trop court ({length} jours)")
            if kind == "christmas" and code[:2] in ORTHODOX:
                if not start <= f"{int(end[:4])}-01-07" <= end:
                    problems.append(f"{code} : Noël orthodoxe hors de {start} {end}")
            elif kind == "christmas" and not (start <= f"{start[:4]}-12-28" <= end and (
                    start[5:] >= "12-05" or code[:2] in CALENDAR_YEAR and start[5:] >= "11-15")):
                problems.append(f"{code} : Noël hors de {start} {end}")
            if last and start <= last[2] and kind != "day" and last[0] != "day":
                problems.append(f"{code} : {last[0]} et {kind} se chevauchent le {start}")
            if last is None or end > last[2]:
                last = (kind, start, end)
        if "*" not in waived:
            first = [kind for kind, start, end in region["periods"] if "2026-09-01" <= start <= "2027-08-31"]
            # Ni l'Italie ni l'Espagne n'ont de vacances d'automne.
            expected = () if code[:2] in CALENDAR_YEAR else ("autumn", "christmas", "summer") if code[:2] in AUTUMN else (
                "christmas", "summer")
            if code[:2] in ORTHODOX:
                expected = ("summer",)  # Noël ou hiver : l'un des deux couvre le 7 janvier
            if code[:2] in CALENDAR_YEAR and not region["periods"]:
                problems.append(f"{code} : aucune période")
            for kind in expected:
                if kind not in first and kind not in waived:
                    problems.append(f"{code} : pas de « {kind} » en 2026-2027")
        for day, name, _ in region["days"]:
            datetime.date.fromisoformat(day)
            if name not in data["names"]:
                problems.append(f"{code} : jour férié sans nom « {name} »")
        if len([day for day in region["days"] if day[0][:4] == "2027"]) < 7 and code[:2] not in NO_PUBLIC_HOLIDAYS:
            problems.append(f"{code} : trop peu de jours fériés en 2027")
    for country, first, last, targets in data["postcodes"]:
        problems += [f"code postal {country} {first} : région inconnue {t}" for t in targets
                     if not any(code == t or code.startswith(t + "-") for code in codes)]
    return problems


def regressions(old, new, today):
    """Une source qui se vide ou change d'un coup ne doit rien écraser."""
    problems, after = [], {region["code"]: region for region in new["regions"]}
    for region in old["regions"]:
        code = region["code"]
        if code not in after:
            problems.append(f"{code} : région disparue")
            continue
        for key, index in (("periods", 1), ("days", 0)):
            future = lambda r: [item for item in r[key] if item[index] > str(today)]
            if len(future(after[code])) < 0.8 * len(future(region)):
                problems.append(f"{code} : {key} passe de {len(future(region))} à {len(future(after[code]))}")
    return problems


def text(data):
    """JSON stable, une région par ligne : chaque changement de date se lit dans l'historique."""
    dump = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    parts = [f'"{key}":' + dump(data[key]) for key in ("schema", "generated", "sources", "names")]
    parts.append('"regions":[\n' + ",\n".join(map(dump, data["regions"])) + "\n]")
    parts.append('"postcodes":' + dump(data["postcodes"]))
    return "{" + ",\n".join(parts) + "}\n"


# Codes postaux

GERMAN_STATES = dict(zip("01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16".split(),
                         "SH HH NI HB NW HE RP BW BY SL BE BB MV SN ST TH".split()))
FRENCH_ZONES = {
    "FR-A": "01 03 07 15 16 17 19 21 23 24 25 26 33 38 39 40 42 43 47 58 63 64 69 70 71 73 74 79 86 87 89 90",
    "FR-B": "02 04 05 06 08 10 13 14 18 22 27 28 29 35 36 37 41 44 45 49 50 51 52 53 54 55 56 59 60 61 62 72 76 80 83 84 85 88",
    "FR-B-AM": "57 67 68", "FR-C": "09 11 12 30 31 32 34 46 48 65 66 75 77 78 81 82 91 92 93 94 95", "FR-CO": "20",
    "FR-GP": "971", "FR-MQ": "972", "FR-GF": "973", "FR-RE": "974", "FR-PM": "975", "FR-YT": "976", "FR-PF": "987",
}


def ranges(found):
    """Fusionne les codes voisins qui mènent aux mêmes régions ; un code inconnu entre deux ne gêne pas la proposition."""
    result = []
    for code in sorted(found):
        regions = sorted(found[code])
        if result and result[-1][2] == regions:
            result[-1][1] = code
        else:
            result.append([code, code, regions])
    return result


def postcodes(swiss, german):
    found = {country: {} for country in COUNTRIES}
    with open(swiss, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file, delimiter=";"):
            if row["Kantonskürzel"]:
                found["CH"].setdefault(row["PLZ4"], set()).add("CH-" + row["Kantonskürzel"])
    # « 3000 Berne », « 1200 Genève » : codes généraux absents de l'annuaire des rues, mais souvent saisis.
    for code in sorted(found["CH"]):
        general = code[:2] + "00"
        if code[2] == "0" and general not in found["CH"]:
            found["CH"][general] = found["CH"][code]
    with open(german, encoding="utf-8", newline="") as file:
        for row in csv.reader(file):
            if len(row) > 3 and re.fullmatch(r"\d{5}", row[1]) and row[3][:2] in GERMAN_STATES:
                found["DE"].setdefault(row[1], set()).add("DE-" + GERMAN_STATES[row[3][:2]])
    rows = [[country, *line] for country in ("CH", "DE") for line in ranges(found[country])]
    for zone, places in FRENCH_ZONES.items():
        rows += [["FR", place.ljust(5, "0"), place.ljust(5, "9"), [zone]] for place in places.split()]
    rows += [["PT", "1000", "8999", ["PT-1", "PT-2", "PT-3"]], ["PT", "9000", "9499", ["PT-MA"]], ["PT", "9500", "9999", ["PT-AC"]]]
    with open(HERE / "postcodes.tsv", "w", encoding="utf-8") as file:
        file.write("country\tfirst\tlast\tregions\n")
        for country, first, last, regions in sorted(rows, key=lambda row: row[:2]):
            file.write(f"{country}\t{first}\t{last}\t{','.join(regions)}\n")


def main(arguments):
    today = datetime.datetime.now(datetime.timezone.utc).date()
    command, rest = (arguments[0], arguments[1:]) if arguments else ("", [])
    if command == "fetch" and len(rest) == 1:
        fetch(pathlib.Path(rest[0]), today)
    elif command == "build" and len(rest) == 2:
        path = pathlib.Path(rest[1])
        previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        data = build(pathlib.Path(rest[0]), today, previous)
        path.write_text(text(data), encoding="utf-8")
        print(f"{len(data['regions'])} régions, {sum(len(r['periods']) for r in data['regions'])} périodes, "
              f"{path.stat().st_size // 1024} Ko")
    elif command == "check" and len(rest) == 1:
        problems = check(json.loads(pathlib.Path(rest[0]).read_text(encoding="utf-8")))
        if problems:
            raise Invalid("\n".join(problems))
        print("Calendriers valides")
    elif command == "postcodes" and len(rest) == 2:
        postcodes(*rest)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Invalid as error:
        sys.exit(f"Rien n'est publié :\n{error}")
