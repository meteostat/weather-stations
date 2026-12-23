# Weather Stations

A weather station is a location where meteorological data is measured. Most countries operate public weather station networks in order to monitor weather and climate. This repository provides a list of public weather stations everyone can contribute to. The data is maintained by [Meteostat](https://meteostat.net).

You can download the list of weather stations, including Meteostat inventory data, in JSON format:

* [**Full dump**](https://bulk.meteostat.net/v2/stations/full.json.gz) with all weather stations
* [**Lite dump**](https://bulk.meteostat.net/v2/stations/lite.json.gz) with active weather stations only

The station metadata is also available as a [**SQLite database**](https://data.meteostat.net/stations.db) and as a [**Parquet file**](https://data.meteostat.net/stations.parquet).
The Parquet file holds one row per station with the columns `id`, `name` (English), `names` (map of other languages), `country`, `region`, `latitude`, `longitude`, `elevation`, `timezone` and `identifiers` (map of identifier keys to values, e.g. `identifiers['icao']`).
Parquet readers can fetch only the columns they need via HTTP range requests:

```sql
-- DuckDB
SELECT id, latitude, longitude FROM 'https://data.meteostat.net/stations.parquet';
```

Inventory data is published as a separate [**Parquet file**](https://data.meteostat.net/inventory.parquet) with one row per station, provider and parameter. It provides the columns `station`, `provider`, `parameter`, `start`, `end` (dates) and `completeness` (percent). The file is sorted by station, so readers only download the parts they need when filtering by station:

```sql
-- DuckDB
SELECT provider, parameter, start, "end", completeness
FROM 'https://data.meteostat.net/inventory.parquet'
WHERE station = '10637';
```

Additional information about the Meteostat bulk data interface is available in the [documentation](https://dev.meteostat.net/bulk).

## Data Structure

The `stations` directory contains one JSON file per weather station. The files are named after the station's Meteostat ID and hold one JSON object which describes the respective weather station.

### Properties

The format of a station file is defined in [`stations.schema.json`](stations.schema.json). Each weather station must provide the following properties. Missing values are defined as `null`. The following properties are mandatory and must be present in a station file. Additional properties, like all entries under `identifiers`, are optional and should only be included if set.

* `id`: Meteostat ID (_String_)
* `name`: Name in different languages (_Object_)
* `country`: ISO 3166-1 alpha-2 country code, e.g. CA for Canada (_String_)
* `region`: ISO 3166-2 state or region code, e.g. TX for Texas (_String_)
* `identifiers`: Identifiers (_Object_)
* `location`: Geographic location (_Object_)
  * `latitude`: Latitude (_Float_)
  * `longitude`: Longitude (_Float_)
  * `elevation`: Elevation in meters (_Integer_)
* `timezone`: Time zone (_String_)

## Formatting

* All files in the `stations` directory are named after the station's Meteostat ID.
* Names of weather stations are capitalized.
* Use short and descriptive names for a weather station.
* Many weather stations are located at aerodromes. When naming weather stations please refer to aerodromes, which involve air cargo or passengers, as *airports* and use the term *airfield* if they don't.

## Migrations

Some changes of the station list leave wrong data behind in the Meteostat time series data, e.g. data fetched with another station's identifiers, or data computed for a wrong location. A pull request with such a change should add a migration to the `migrations` directory, which describes the cleanup. Its format is defined in [`migrations.schema.json`](migrations.schema.json).
The weekly garbage collection adds a delete migration for the stations it removes.

## Deprecated Files

The files `stations.db`, `locations.csv.gz` and `schema.json` in this repository are deprecated. Please use the [SQLite database](https://data.meteostat.net/stations.db) or the [Parquet file](https://data.meteostat.net/stations.parquet) instead of `stations.db` and `locations.csv.gz`, and [`stations.schema.json`](stations.schema.json) instead of `schema.json`.

## Contributing

If you want to add a new weather station, update some information or correct an error, please either correct/update the affected file(s) & create a pull request or fill an issue & describe your concern. We will review each request and update the list accordingly. Once your changes are merged into the `main` branch they will be visible in all Meteostat products within a few days.

## Data License

The list of weather stations is available under the [Creative Commons Attribution 4.0 International Public License](https://creativecommons.org/licenses/by/4.0/legalcode).
