/* Shared by the license mockups: licenses, their elements and symbols. */
const DEED = "https://creativecommons.org/";
/* From open to closed. `has` lists the elements; everything visible is derived from it. */
const LICENSES = [
  { id: "cc0-1.0", name: "CC0 1.0", title: "Ohne Bedingungen", has: [], url: "publicdomain/zero/1.0/deed.de",
    text: "Alle dürfen alles damit machen, auch ohne dich zu nennen." },
  { id: "by-4.0", name: "CC BY 4.0", title: "Namensnennung", has: ["by"],
    text: "Alle dürfen die Folien nutzen und verändern, wenn sie dich nennen." },
  { id: "by-sa-4.0", name: "CC BY-SA 4.0", title: "Namensnennung, gleiche Bedingungen", has: ["by", "sa"],
    text: "Wie CC BY. Wer etwas Verändertes weitergibt, nimmt dafür dieselbe Lizenz." },
  { id: "by-nc-4.0", name: "CC BY-NC 4.0", title: "Namensnennung, nicht kommerziell", has: ["by", "nc"],
    text: "Nutzen und verändern mit deinem Namen, aber nicht kommerziell." },
  { id: "by-nc-sa-4.0", name: "CC BY-NC-SA 4.0", title: "Namensnennung, nicht kommerziell, gleiche Bedingungen", has: ["by", "nc", "sa"],
    text: "Nicht kommerziell, mit deinem Namen. Verändertes wird unter derselben Lizenz weitergegeben." },
  { id: "by-nd-4.0", name: "CC BY-ND 4.0", title: "Namensnennung, keine Bearbeitungen", has: ["by", "nd"],
    text: "Weitergeben mit deinem Namen, auch kommerziell, aber nur unverändert." },
  { id: "by-nc-nd-4.0", name: "CC BY-NC-ND 4.0", title: "Namensnennung, nicht kommerziell, keine Bearbeitungen", has: ["by", "nc", "nd"],
    text: "Nur unverändert, nicht kommerziell und mit deinem Namen weitergeben." },
  { id: "", name: "Keine Angabe", title: "Nur nach Rückfrage", has: null,
    text: "Andere dürfen die Folien ansehen. Für alles Weitere müssen sie dich in der Regel fragen." },
];
const ELEMENTS = {
  by: { code: "BY", word: "Name nennen", glyph: '<circle cx="12" cy="7.5" r="3.5"/><path d="M5 20c.4-4.3 3.2-6.5 7-6.5s6.6 2.2 7 6.5"/>' },
  nc: { code: "NC", word: "Nicht kommerziell", glyph: '<path d="M16.5 7.2a6 6 0 1 0 0 9.6M5 10.5h7.5M5 13.5h7.5"/><path class="strike" d="M4 4l16 16"/>' },
  sa: { code: "SA", word: "Gleiche Lizenz", glyph: '<path d="M19 12a7 7 0 1 1-2.1-5"/><path d="M19.5 3v4.5H15"/>' },
  nd: { code: "ND", word: "Nicht verändern", glyph: '<path d="m5 19 1-4.5L15.5 5 19 8.5 9.5 18z"/><path class="strike" d="M4 4l16 16"/>' },
};
/* Licenses besides Creative Commons with nearly the same rules, by elements. `differs` names the most
   important difference and is always shown. Why only this one: licenses.md. */
const OTHERS = {
  "by-sa": [
    { id: "lal-1.3", name: "Lizenz Freie Kunst 1.3", made: "Für Kunst und alle anderen Werke, kompatibel mit CC BY-SA 4.0", differs: "Wer weitergibt, sagt auch, wo das Original zu finden ist.", url: "https://artlibre.org/licence/lal/de1-3/" },
  ],
};
