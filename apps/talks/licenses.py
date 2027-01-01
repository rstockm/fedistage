"""The licenses a speaker can choose for the slides. Why these: docs/ux/license-picker/licenses.md."""

from dataclasses import dataclass

from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

CC = "https://creativecommons.org/"
PRESET = "by-sa-4.0"
_SHARE_ALIKE = _(
    "Alle dürfen die Folien mit deinem Namen nutzen. Verändertes geben sie unter derselben Lizenz weiter."
)


@dataclass(frozen=True)
class License:
    key: str  # as stored in Version.license
    name: str
    elements: tuple[str, ...]  # of ELEMENTS; empty: no conditions
    title: str  # for readers of the talk
    text: str  # for the speaker
    url: str
    about: str = ""  # only besides Creative Commons: what it is for
    differs: str = ""  # only besides Creative Commons: the main difference
    english: str = ""  # only besides Creative Commons: address of the English text

    @property
    def deed(self) -> str:
        """The summary in the language of the page, as far as we know its address."""
        german = (get_language() or "").startswith("de")
        if self.url.startswith(CC):
            return f"{self.url}deed.de" if german else self.url
        return self.url if german else self.english


@dataclass(frozen=True)
class Element:
    """One side of the frame. What it says when switched on and off: headline and explanation."""

    key: str
    place: str
    on: tuple[str, str]
    off: tuple[str, str]


ELEMENTS = (
    Element(
        "by",
        "bottom",
        (_("Name nennen"), _("Du stehst immer dabei")),
        (_("Ohne Namen"), _("Dich zu nennen ist freiwillig")),
    ),
    Element(
        "nc",
        "top",
        (_("Nicht kommerziell"), _("Kein Einsatz für Geschäfte")),
        (_("Auch kommerziell"), _("Jeder Zweck ist erlaubt")),
    ),
    Element(
        "sa",
        "left",
        (_("Gleiche Lizenz"), _("Gilt auch für Bearbeitungen")),
        (_("Andere Lizenz"), _("Bearbeitungen dürfen eine eigene haben")),
    ),
    Element(
        "nd",
        "right",
        (_("Nicht verändern"), _("Nur im Original weitergeben")),
        (_("Verändern erlaubt"), _("Auch bearbeitet weitergeben")),
    ),
)

# From open to closed. Creative Commons first: the picker takes the first match for a set of elements.
ALL = (
    License(
        "cc0-1.0",
        "CC0 1.0",
        (),
        _("Ohne Bedingungen"),
        _("Alle dürfen alles damit machen, auch ohne dich zu nennen."),
        f"{CC}publicdomain/zero/1.0/",
    ),
    License(
        "by-4.0",
        "CC BY 4.0",
        ("by",),
        _("Namensnennung"),
        _("Alle dürfen die Folien nutzen und verändern, wenn sie dich nennen."),
        f"{CC}licenses/by/4.0/",
    ),
    License(
        "by-sa-4.0",
        "CC BY-SA 4.0",
        ("by", "sa"),
        _("Namensnennung, gleiche Bedingungen"),
        _SHARE_ALIKE,
        f"{CC}licenses/by-sa/4.0/",
    ),
    License(
        "lal-1.3",
        _("Lizenz Freie Kunst 1.3"),
        ("by", "sa"),
        _("Namensnennung, gleiche Bedingungen"),
        _SHARE_ALIKE,
        "https://artlibre.org/licence/lal/de1-3/",
        about=_("Für Kunst und alle anderen Werke, kompatibel mit CC BY-SA 4.0."),
        differs=_("Sie verlangt immer die Angabe, wo das Original zu finden ist."),
        english="https://artlibre.org/licence/lal/en/",
    ),
    License(
        "by-nc-4.0",
        "CC BY-NC 4.0",
        ("by", "nc"),
        _("Namensnennung, nicht kommerziell"),
        _("Nutzen und verändern mit deinem Namen, aber nicht kommerziell."),
        f"{CC}licenses/by-nc/4.0/",
    ),
    License(
        "by-nc-sa-4.0",
        "CC BY-NC-SA 4.0",
        ("by", "nc", "sa"),
        _("Namensnennung, nicht kommerziell, gleiche Bedingungen"),
        _("Nicht kommerziell und mit deinem Namen. Verändertes geben alle unter derselben Lizenz weiter."),
        f"{CC}licenses/by-nc-sa/4.0/",
    ),
    License(
        "by-nd-4.0",
        "CC BY-ND 4.0",
        ("by", "nd"),
        _("Namensnennung, keine Bearbeitungen"),
        _("Weitergeben mit deinem Namen, auch kommerziell, aber nur unverändert."),
        f"{CC}licenses/by-nd/4.0/",
    ),
    License(
        "by-nc-nd-4.0",
        "CC BY-NC-ND 4.0",
        ("by", "nc", "nd"),
        _("Namensnennung, nicht kommerziell, keine Bearbeitungen"),
        _("Nur unverändert, nicht kommerziell und mit deinem Namen weitergeben."),
        f"{CC}licenses/by-nc-nd/4.0/",
    ),
)
BY_KEY = {license.key: license for license in ALL}
