# Data Cleaning

Before text can be embedded or chunked, it has to be cleaned. Raw text scraped from
the web or copied from documents is *noisy* — HTML tags, broken spacing, and
inconsistent casing all add garbage that pollutes the embedding. Garbage in,
garbage out.

## The noisy input

Here are a few messy sentences, the kind you actually get from a scrape:

```
<p>OUR Office is OPEN   from 9 AM to 6 PM.</p>
<div>Employees get 12  Casual Leaves   per YEAR.</div>
<span>Contact: HR@company.com &amp; ext. 4521</span>
```

Notice the problems: HTML tags (`<p>`, `<div>`, `<span>`), random extra spaces,
SHOUTING capitals, and an HTML entity (`&amp;` instead of `&`).

## The cleaning steps

We fix this in stages, each step removing one kind of noise.

### 1. Remove HTML

Strip the tags and decode HTML entities so only the real text remains.

```
OUR Office is OPEN   from 9 AM to 6 PM.
Employees get 12  Casual Leaves   per YEAR.
Contact: HR@company.com & ext. 4521
```

### 2. Remove extra spaces

Collapse runs of whitespace (and stray newlines/tabs) into single spaces, then
trim the ends.

```
OUR Office is OPEN from 9 AM to 6 PM.
Employees get 12 Casual Leaves per YEAR.
Contact: HR@company.com & ext. 4521
```

### 3. Normalize

Make the casing consistent — usually lowercase — so "YEAR", "Year" and "year"
all become the same token and don't split the meaning across variants.

```
our office is open from 9 am to 6 pm.
employees get 12 casual leaves per year.
contact: hr@company.com & ext. 4521
```

### 4. Extract useful metadata

Before throwing anything away, pull out structured bits worth keeping on the side
— emails, phone/extension numbers, dates, numbers. These become searchable fields
or chunk tags later.

```
email:     hr@company.com
extension: 4521
hours:     9 am - 6 pm
leave:     12 casual leaves / year
```

### 5. Final clean document

What's left is clean, consistent text ready to embed or chunk, plus the metadata
captured alongside it.

```
our office is open from 9 am to 6 pm.
employees get 12 casual leaves per year.
contact: hr@company.com & ext. 4521
```

## Why it matters

Every step reduces noise so the embedding model sees *meaning*, not markup. Clean
input makes chunk boundaries cleaner, similarity scores more reliable, and
retrieval more accurate down the line.
