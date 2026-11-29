"""The two harvested OJS journals (verified 2026-11-11)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    key: str
    name: str
    oai_base: str
    registry_title: str   # query for the hybrid registry search that yields journal_id


SOURCES = {
    "aitu": Source("aitu", "Scientific Journal of Astana IT University",
                   "https://journal.astanait.edu.kz/index.php/ojs/oai",
                   "Scientific Journal of Astana IT University"),
    "enu": Source("enu", "Bulletin of L.N. Gumilyov ENU, Mathematics, Computer Science, Mechanics series",
                  "https://bulmathmc.enu.kz/index.php/main/oai",
                  "Л.Н.Гумилев атындағы Еуразия ұлттық университетінің хабаршысы. "
                  "Математика, компьютерлік ғылымдар, механика сериясы"),
}
