## Decisions

- Site symbols are one vendored SVG sprite chosen by host name, not fetched favicons: no requests to
  other sites, nothing to cache. The set follows the links of the published talks (245 links on 148
  hosts: a few large sites, then a long tail).
- Links are parsed when the page is shown; nothing is stored, so existing talks get them too.
- A line break inside an address is rejoined only where the line ends or the next one starts like
  the middle of an address. A wrongly joined link is worse than a shortened one.
- Known limit: `pdftotext` drops a hyphen at a line end while extracting, so an address wrapped
  there on the slide is already wrong in the reading text. That belongs to the import.
