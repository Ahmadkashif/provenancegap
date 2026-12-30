# Data and sources

## Art Institute of Chicago public data

- **Source:** the museum's data dump, https://artic-api-data.s3.amazonaws.com/artic-api-data.tar.bz2, linked from https://api.artic.edu/docs/. The museum asks for the dump to be used in place of many API calls.
- **Licence pages read on 2026-12-31:** https://api.artic.edu/docs/ and https://www.artic.edu/terms
- **Terms:** the API states that, apart from the `description` field (CC BY 4.0), "All other data in this response is licensed under a Creative Commons Zero (CC0) 1.0 designation and the Terms and Conditions of artic.edu." The terms page says of CC0 data: "for any purpose, including commercial and noncommercial uses, without additional permission from AIC". The `description` field is not used.
- **Fetched:** 2026-12-31, one file, with `scripts/fetch_data.py`.
- **In this repo:** 58 ownership texts with title and date: 8 in `examples/works.json` (also on the demo page) and 50 in `study/labels.json`. The rest is not included. No images are used.

The museum has not reviewed or endorsed this project.

## Pages behind the checks

These were read for facts and short quotes. None is copied into the repo.

- American Association of Museums (now American Alliance of Museums), guidelines on objects taken during the Nazi era, copy held by WIPO: https://wipo.int/tk/en/databases/creative_heritage/docs/aam_guidelines.pdf (read 2026-12-31)
- Los Angeles County Museum of Art, on the 1970 date and the museum directors' guidelines: https://www.lacma.org/es/node/51157 (read 2026-12-31)
