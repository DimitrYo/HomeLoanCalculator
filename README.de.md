# HomeLoanCalculator

[English](README.md) · **Deutsch** · [Українська](README.uk.md)

Ein einfacher Baukreditrechner, der auf Ihrem eigenen Computer läuft. Wählen Sie eines der 27 EU-Länder
oder die Ukraine: Der Rechner prüft Ihren Kredit anhand der dortigen Regeln und rechnet zusammen, wie
viel Geld Sie für den Kauf brauchen.

![Die Seite des Rechners im Browser: Land und Sprache, Angaben zum Kredit, die monatliche Rate, das für den Kauf nötige Geld und die Regeln des Landes](docs/web.png)

## In drei Schritten starten

Sie brauchen weder Python noch Git.

**Windows**

1. Öffnen Sie **PowerShell** über das Startmenü.
2. Fügen Sie diese Zeile ein und drücken Sie die Eingabetaste. Sie installiert
   [uv](https://docs.astral.sh/uv/), das kostenlose Programm, das den Rechner ausführt. Öffnen Sie
   danach ein neues PowerShell-Fenster.

   ```sh
   winget install --id=astral-sh.uv -e
   ```

3. Starten Sie den Rechner:

   ```sh
   uvx --from https://github.com/DimitrYo/HomeLoanCalculator/archive/refs/heads/main.zip homeloan-web
   ```

**macOS und Linux**

1. Öffnen Sie das **Terminal**.
2. Installieren Sie uv und öffnen Sie danach ein neues Terminal-Fenster:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Starten Sie den Rechner mit derselben `uvx`-Zeile wie oben.

Der Rechner öffnet sich in Ihrem Browser, normalerweise unter <http://127.0.0.1:4663/>. Der erste Start
dauert länger, weil uv alles Nötige herunterlädt.

Lassen Sie das PowerShell- oder Terminal-Fenster offen, solange Sie die Seite benutzen. Zum Beenden
drücken Sie dort Strg+C. Zum erneuten Starten führen Sie dieselbe Zeile noch einmal aus. Mit der
Pfeiltaste nach oben holen Sie sie zurück.

## Die Seite benutzen

Wählen Sie oben Land und Sprache. Wählen Sie dann eine Frage und füllen Sie die Felder aus. Das Ergebnis
ändert sich, während Sie tippen.

- **Monatliche Rate.** Was ein Haus oder eine Wohnung im Monat kostet.
- **Wie viel Kredit kann ich mir leisten?** Der Kredit, der zu einer Rate passt, die Sie sich leisten können.
- **Wie lange dauert es?** Wann der Kredit mit der von Ihnen gewählten Rate abbezahlt ist.

Außerdem können Sie:

- **Die Regeln prüfen.** Geben Sie Ihr Einkommen ein, um die Rate mit den Grenzen Ihres Landes zu
  vergleichen.
- **єОселя nutzen.** Wählen Sie die Ukraine und dann Ihre Gruppe. Die Seite trägt die Bedingungen des
  staatlichen Programms ein.
- **Mehr tilgen.** Geben Sie eine zusätzliche Tilgung pro Monat ein und sehen Sie, wie viel Zinsen und
  Zeit Sie sparen.
- **Steuern und Versicherung einrechnen.** Geben Sie die Beträge pro Jahr ein, um die Gesamtsumme für den
  ersten Monat zu sehen.
- **Angebote vergleichen.** Klicken Sie auf **Angebot zum Vergleich merken** und geben Sie dann das nächste
  Angebot ein. Eine Tabelle zeigt die Angebote nebeneinander, bis Sie den Tab schließen, und nennt das
  günstigste.
- **Gebühren einrechnen.** Geben Sie einmalige Gebühren ein (als Betrag, als Prozentsatz des Kredits oder
  beides) und Gebühren pro Monat oder Jahr. Ein niedriger Zinssatz mit hohen Gebühren kann trotzdem das
  schlechtere Angebot sein.
- **Den Zinssatz später ändern.** Ist der Zins nur für einige Jahre fest, geben Sie ein, wann er sich
  ändert, und dazu den neuen Zinssatz. Das geht bis zu zweimal. Die Seite zeigt alle Raten.
- **Den Tilgungsplan behalten.** Laden Sie alle Raten als CSV-Datei für Excel herunter oder drucken Sie
  die Seite.
- **Ihre Zahlen speichern.** Setzen Sie ein Lesezeichen auf die Seite. Es funktioniert, solange der Rechner
  läuft.

Schreiben Sie Beträge so, wie Sie es gewohnt sind: `400000`, `400,000`, `400.000` und `400 000` bedeuten
dasselbe. Auch die Zinssätze `6.5` und `6,5` sind gleich.

**Ihre Zahlen werden nirgendwohin gesendet.** Nur Ihr eigener Computer kann die Seite öffnen. Ihr Browser
speichert die Zahlen in der Seitenadresse. Sie können daher im Verlauf, in Lesezeichen und in
synchronisierten Tabs erscheinen.

## Regeln für 28 Länder

Wenn Sie ein Land wählen, zeigt die Seite:

- **Die Grenzen.** Das kleinste Eigenkapital, die längste Laufzeit und den Anteil Ihres Einkommens, den die
  Raten ausmachen dürfen. Dabei steht jeweils, ob es ein Gesetz, eine Regel der Aufsicht, eine Empfehlung
  oder nur üblich ist.
- **Das Geld, das Sie für den Kauf brauchen.** Eigenkapital, Steuer beim Kauf und Abgaben auf den Kredit.
  Für manche Kosten gibt es keinen festen Satz, etwa wenn der Notar nach einer Staffel abrechnet. Die Seite
  nennt sie, kann sie aber nicht mitrechnen.
- **Weitere Regeln.** Was eine vorzeitige Rückzahlung kosten kann, Pflichtversicherungen und staatliche
  Hilfen.

Jede Regel ist mit ihrer Quelle verlinkt. Wir haben die Regeln am 27. Dezember 2026 geprüft. Schon
beschlossene Änderungen gelten ab ihrem Stichtag, zum Beispiel die strengeren Grenzen in Bulgarien ab dem
1. Februar 2027.

Bitte beachten Sie:

- Das sind Informationen, keine Rechtsberatung. Gesetze ändern sich, und eine Bank kann mehr verlangen als
  die Regeln.
- Der Rechner nimmt an, dass Sie in dem Land leben und eine bestehende Immobilie kaufen, um selbst darin zu
  wohnen. Wo die Regeln je nach Region verschieden sind, gilt die Hauptstadt: Berlin, Brüssel, Madrid,
  Paris, Sofia.
  Ihren eigenen Steuersatz können Sie eintragen.
- Regeln, die von Ihrem Alter oder der Größe Ihrer Familie abhängen, werden beschrieben, aber nicht
  berechnet. Ausnahme ist die Altersgrenze bei єОселя.
- Einige Quellen ließen sich nicht automatisch öffnen. Deshalb stammen einige Regeln von anderen Seiten.
  Dort steht „keine amtliche Quelle“. Für die Ukraine haben wir die Regeln des Betreibers Ukrfinzhytlo
  gelesen, nicht den Erlass Nr. 856 selbst.

Haben Sie einen Fehler gefunden? Die Regeln stehen in
[`src/home_loan_calculator/countries`](src/home_loan_calculator/countries), eine Datei pro Land, jeweils
mit dem Satz, auf dem sie beruhen.

### єОселя

Alle neun Gruppen sind enthalten: Militär, medizinisches Personal, Lehrkräfte, Forschende und Veteranen
(3 %, dann 6 %), Vertriebene, ihre Eltern oder Kinder und andere Staatsbürger (7 %, dann 10 %) sowie das
„Jugendmodell“ ab dem 20. Januar 2027 (7 %, 10 %, dann 12 %). Bis 25 Jahre beträgt das Eigenkapital 10 %
statt 20 %. Die Seite nennt auch die Hilfen von Regionen und Städten.

## Echte Beispiele

Auf der Seite finden Sie Links zu denselben Krediten. Um die Befehle unten auszuführen,
[installieren Sie zuerst `homeloan`](#befehlszeile). Die Befehle antworten auf Englisch und mit englischer
Zahlenschreibweise: `1,049.91` bedeutet 1.049,91.

### Vergleich mit einem amtlichen Formular

Die US-Verbraucherschutzbehörde für Finanzen (CFPB) veröffentlicht ein
[Musterformular für ein Kreditangebot](https://files.consumerfinance.gov/f/201207_cfpb_loan-estimate.pdf)
vom Juli 2012. Alle Eingaben stammen daraus. Wir haben nur Steuer und Versicherung vom Monat auf das Jahr
umgerechnet und die Kreditausfallversicherung von 82 im Monat in 0,6074 % des Kredits pro Jahr.

```sh
homeloan --home-price 180000 --down-payment 18000 --interest 3.875 --years 30 --property-tax 1263.60 --insurance 1209.96 --mortgage-insurance 0.6074
```

```text
Home price                          180,000.00
Down payment                         18,000.00
Loan amount                         162,000.00
Interest rate                           3.875%
Term                                  30 years
Monthly payment                         761.78
Last payment                            764.68
Total interest                      112,243.70
Total paid on the loan              274,243.70
Property tax / month                    105.30
Insurance / month                       100.83
Mortgage insurance / month               82.00
Mortgage insurance ends after 5 years 8 months
Total for first month                 1,049.91
```

Das Formular nennt dieselben 761,78 für Tilgung und Zinsen und gerundet 1.050 insgesamt. Es berechnet die
Kreditausfallversicherung bis zum Ende des 7. Jahres. Bei uns endet sie, sobald der Kredit auf 80 % des
Kaufpreises gesunken ist.

### US-Haus zum Medianpreis, November 2026

Der Maklerverband [National Association of Realtors](https://www.nar.realtor/newsroom/existing-home-sales-decreased-6-2-percent-in-november)
nennt einen Medianpreis von 409.400 Dollar für bestehende Häuser und Wohnungen und einen
durchschnittlichen Zinssatz von 7,20 % bei 30 Jahren. Die 20 % Eigenkapital, die Laufzeit von 30 Jahren und
die zusätzlichen 200 im Monat sind unsere Annahmen.

```sh
homeloan --home-price 409400 --down-payment 20% --interest 7.2 --years 30 --extra 200
```

```text
Home price                           409,400.00
Down payment                          81,880.00
Loan amount                          327,520.00
Interest rate                              7.2%
Term                                   30 years
Monthly payment with extra             2,423.17
Last payment                           1,151.37
Total interest                       347,272.63
Total paid on the loan               674,792.63
Extra per month                          200.00
Repaid in                     23 years 3 months
Time saved                     6 years 9 months
Interest saved                       125,544.75
```

Ohne die zusätzlichen 200 beträgt die Rate 2.223,17, und der Kredit läuft die vollen 30 Jahre.

### Durchschnittskredit in Frankreich, Oktober 2026

Die [Banque de France](https://www.banque-france.fr/fr/publications-et-statistiques/statistiques/panorama-des-prets-lhabitat-des-menages-octobre-2026)
nennt einen durchschnittlichen Zinssatz von 3,37 %, eine durchschnittliche Laufzeit von 22 Jahren und
8 Monaten (272 Monate) und einen durchschnittlichen Kredit von etwas unter 200.000 Euro. Wir rechnen mit
genau 200.000 und gleichbleibenden Raten.

```sh
homeloan --principal 200000 --interest 3.37 --periods 272
```

```text
Loan amount                          200,000.00
Interest rate                             3.37%
Term                          22 years 8 months
Monthly payment                        1,052.52
Last payment                           1,053.00
Total interest                        86,285.92
Total paid on the loan               286,285.92
```

### Kredit mit Zinsänderung: єОселя in der Ukraine

Das staatliche Programm [єОселя](https://eoselia.diia.gov.ua/) vergibt Kredite für bis zu 20 Jahre zu 3 % in
den ersten 10 Jahren und danach zu 6 % (für andere Gruppen 7 %, dann 10 %). Auf der Website steht ein
Beispiel: Eine Ärztin oder ein Arzt kauft eine Wohnung für 2.294.775 Hrywnja mit 20 % Eigenkapital zu 3 %.
Die Laufzeit von 20 Jahren ist unsere Annahme.

```sh
homeloan --home-price 2294775 --down-payment 20% --interest 3 --years 20 --type diff --rate-change-after 10 --later-rate 6 --fee 47948 --fee-percent 1
```

```text
Home price                    2,294,775.00
Down payment                    458,955.00
Loan amount                   1,835,820.00
Interest rate                           3%
Term                              20 years
First payment                    12,238.80
Rate changes after                10 years
New interest rate                       6%
First payment after change       12,238.80
Last payment                      7,687.50
Total interest                  691,874.77
Total paid on the loan        2,527,694.77
One-off fees                     66,306.20
Total cost with fees          2,594,000.97
```

Die einmaligen Kosten stammen aus demselben Beispiel: eine Bankgebühr von 1 % des Kredits und 47.948 für die
Abgabe an die Rentenkasse, das Wertgutachten und den Notar.

Die Website nennt eine Monatsrate von 12.176. Das entspricht der ersten von fallenden Raten (`--type diff`)
mit Zinsen für 30 von 365 Tagen. Wir rechnen den Monat als ein Zwölftel des Jahres, das ergibt 63 mehr. Die
Website sagt nicht, welche Art der Rückzahlung gemeint ist. Fragen Sie deshalb die Bank.

## Wenn etwas nicht klappt

| Was Sie sehen | Was Sie tun können |
| --- | --- |
| `uvx` wird nicht erkannt oder nicht gefunden | Öffnen Sie ein neues PowerShell- oder Terminal-Fenster und versuchen Sie es noch einmal. |
| `winget` wird nicht erkannt | [Installieren Sie uv](https://docs.astral.sh/uv/getting-started/installation/) auf einem anderen Weg. |
| Es öffnet sich kein Browser | Kopieren Sie die Adresse aus dem PowerShell- oder Terminal-Fenster in Ihren Browser. |
| Die Seite meldet, dass der Rechner nicht läuft | Starten Sie ihn wie zuvor und laden Sie die Seite neu. |
| „Port 4663 is in use“ (Port 4663 ist belegt) | Nehmen Sie die neue Adresse, die unter dieser Meldung steht. |
| Der Start scheitert ohne Internet | Schreiben Sie `uvx --offline` statt `uvx`. Das geht nach dem ersten Start. |
| Ein Betrag wird nicht angenommen | Verwenden Sie nur Ziffern, zum Beispiel `400000`. `400k` geht nicht. |
| Excel zeigt die CSV-Datei in einer einzigen Spalte | Importieren Sie sie über **Daten > Aus Text/CSV** und wählen Sie das Komma als Trennzeichen. |

Normalerweise bekommen Sie bei jedem Start die neueste Version. Um sie zu erzwingen, schreiben Sie
`uvx --refresh` statt `uvx`.

## Was die Zahlen enthalten

Das Ergebnis ist eine Schätzung, keine Finanzberatung.

- Zinsen werden monatlich berechnet. Bei Banken, die Tage zählen oder anders runden, weichen die Zahlen
  leicht ab.
- Der Zinssatz bleibt gleich, wenn Sie keine Änderung eingeben. Nach einer Änderung werden gleichbleibende
  Raten aus der Restschuld und den restlichen Monaten neu berechnet. Kennt noch niemand den späteren
  Zinssatz, probieren Sie mehrere aus.
- Raten sind auf ganze Cent gerundet. Die letzte kann daher etwas abweichen.
- Grundsteuer und Versicherung bleiben jedes Jahr gleich. Sie zählen zur monatlichen Gesamtsumme, aber nicht
  zu „Insgesamt für den Kredit gezahlt“.
- Die Kreditausfallversicherung fällt an, solange Sie mehr als 80 % des ursprünglichen Kaufpreises schulden.
  Bei Ihrer Bank können andere Regeln gelten.
- Gebühren zählen nur, wenn Sie sie eingeben. Einmalige Gebühren zahlen Sie zu Beginn; sie erhöhen den Kredit
  nicht. Eine Jahresgebühr fällt für jedes angefangene Jahr des Kredits an. Die monatliche Gesamtsumme enthält
  ein Zwölftel davon.
- „Kostet insgesamt am wenigsten“ vergleicht Zinsen plus Gebühren. Nicht berücksichtigt sind die
  Kreditausfallversicherung und dass Geld heute mehr wert ist als in 20 Jahren.
- Nicht enthalten: Kaufnebenkosten, Vorfälligkeitsentschädigungen und Steuervorteile.

## Befehlszeile

So installieren Sie die Befehle `homeloan` und `homeloan-web` dauerhaft:

```sh
uv tool install https://github.com/DimitrYo/HomeLoanCalculator/archive/refs/heads/main.zip
```

Werden sie danach nicht gefunden, führen Sie `uv tool update-shell` aus und öffnen Sie ein neues Fenster. Zum
Aktualisieren führen Sie `uv tool upgrade home-loan-calculator` aus. Was sich geändert hat, steht im
[Änderungsprotokoll](CHANGELOG.md) (auf Englisch).

Geben Sie den Zinssatz an und zwei der drei Werte Kreditbetrag, Laufzeit und Rate. `homeloan` berechnet den
dritten:

```sh
homeloan --home-price 400000 --down-payment 20% --interest 6.5 --years 30
homeloan --payment 2000 --interest 6.5 --years 30
homeloan --principal 320000 --interest 6.5 --payment 2500
```

<details>
<summary>Alle Optionen</summary>

| Option | Bedeutung |
| --- | --- |
| `--interest PERCENT` | Zinssatz pro Jahr, zum Beispiel `6.5`. Pflichtangabe; `0` ist erlaubt. |
| `--principal AMOUNT` | Kreditbetrag. |
| `--home-price AMOUNT` | Kaufpreis, statt `--principal`. |
| `--down-payment AMOUNT\|PERCENT%` | Eigenkapital, wird vom Kaufpreis abgezogen: `80000` oder `20%`. |
| `--years YEARS` / `--periods MONTHS` | Laufzeit in Jahren oder Monaten, bis zu 100 Jahre. |
| `--payment AMOUNT` | Monatliche Rate, ohne zusätzliche Tilgung. |
| `--extra AMOUNT` | Zusätzliche Tilgung pro Monat. |
| `--rate-change-after YEARS`, `--later-rate PERCENT` | Eine Zinsänderung während der Laufzeit. Braucht die Laufzeit. `--payment` ist dann die Rate vor der Änderung. |
| `--rate-change-after-2 YEARS`, `--later-rate-2 PERCENT` | Eine zweite Änderung; die Jahre zählen ab Beginn. |
| `--country CODE` | Prüft die Regeln eines Landes, zum Beispiel `AT` oder `UA`. |
| `--income AMOUNT`, `--other-loans AMOUNT` | Ihr Einkommen und die Raten für andere Kredite pro Monat, für `--country`. |
| `--first-home yes` | Sie hatten noch nie Wohneigentum, für `--country`. |
| `--purchase-tax PERCENT` | Grunderwerbsteuer in Ihrer Region, für `--country`. |
| `--type annuity\|diff` | Gleichbleibende Raten (Standard) oder fallende Raten. `diff` braucht Kreditbetrag und Laufzeit. |
| `--property-tax AMOUNT`, `--insurance AMOUNT` | Grundsteuer und Gebäudeversicherung pro Jahr. |
| `--mortgage-insurance PERCENT` | Kreditausfallversicherung pro Jahr, in Prozent des ursprünglichen Kredits. Braucht `--home-price`. |
| `--fee AMOUNT`, `--fee-percent PERCENT` | Einmalige Gebühren: ein Betrag, ein Prozentsatz des Kredits oder beides. |
| `--fee-monthly AMOUNT`, `--fee-yearly AMOUNT` | Gebühren, die bis zur vollen Rückzahlung anfallen. |
| `--schedule` | Zeigt zusätzlich alle Raten (Text und JSON). |
| `--format text\|json\|csv` | Ausgabeformat. `csv` ist immer der Tilgungsplan. |

- In einem Betrag trennt ein Punkt oder Komma vor genau drei Ziffern die Tausender: `1.234` bedeutet
  eintausendzweihundertvierunddreißig. Bei Zinssatz und Laufzeit ist es immer das Dezimalzeichen.
- Setzen Sie Beträge mit Leerzeichen in Anführungszeichen: `"400 000"`. In einer `.bat`-Datei schreiben Sie
  `20%%` statt `20%`.
- Bei ungültigen Eingaben nennt das Programm den Grund und endet mit dem Code 2.
- Bei `homeloan-web` wählen Sie mit `--port PORT` den Port. Mit `--no-browser` wird nur die Adresse angezeigt.
- Eine CSV-Datei bekommen Sie am besten über den Link auf der Seite. In Windows PowerShell 5.1 erzeugt
  `--format csv > file.csv` eine Datei, die Excel in einer einzigen Spalte zeigt.

</details>

JSON-Ausgabe, Python-Schnittstelle, Formeln und Hinweise zur Entwicklung finden Sie in der
[englischen README](README.md#command-line).

## Lizenz

[MIT](LICENSE)
