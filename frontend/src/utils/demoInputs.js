// The exact inputs typed, and the names and articles clicked, in docs/demo_script.md. Chosen from our own
// exploration of the live API: none of these words or ids may occur under eval/
// (checked by src/i18n/noEvalNames.test.js, which also checks docs/demo_script.md contains every one verbatim).
export const DEMO_INPUTS = {
  crossLang: 'игра гобанг',
  advanced: 'TITLE-ABS-KEY(robot*) AND PUBYEAR > 2019',
  advancedBad: 'TITLE-ABS-KEY(robot* AND PUBYEAR > 2019',
  author: 'Айткожа Жангельди',
};

// Names the presenter is told to look at or click.
export const DEMO_CLICKS = {
  authorCard: 'Aitkozha, Zhangeldi',
  coauthor: 'Kerimkhulle, Seyit',
  paper: 'COMBINED APPROACH BASED ON HARALICK AND GABOR FEATURES',
  crossLangHit: 'AN EFFICIENT APPROACH FOR THE IMPLEMENTATION OF THE GOBANG GAME',
};

// Article ids shown in the demo (crossLangHit, paper); they must not be pooled, judged or targeted in eval/.
export const DEMO_ARTICLE_IDS = [1010, 1182];
// Ask questions in the demo are the example chips (translations askEx1 and askEx3), not listed here.

// Example chips on the home page, per UI language and scope. Written by us from our own exploration of the
// live API; typed words (articles, journals, authors) are absent from eval/ and the Ask questions are far
// from every RAG question (checked by src/i18n/noEvalNames.test.js). Chips fill the field; they are not
// listed in docs/demo_script.md.
export const HOME_EXAMPLES = {
  en: {
    articles: ['epidemic', 'fiber optic', 'startup incubation'],
    journals: ['turkology', 'geodesy', 'oncology'],
    authors: ['Сатыбалдина Дина', 'Андрашко Юрий', 'Мухатаев Айдос'],
    ask: [
      'How was the COVID-19 epidemic modelled in Kazakhstan?',
      'What do the journals say about startup incubation at universities?',
      'Which papers apply federated learning to protect data privacy?',
    ],
  },
  ru: {
    articles: ['воспламенение метана', 'эпидемия', 'хирургический манипулятор'],
    journals: ['тюркология', 'геодезия', 'лингвистика'],
    authors: ['Сатыбалдина Дина', 'Андрашко Юрий', 'Мухатаев Айдос'],
    ask: [
      'Как моделировали эпидемию COVID-19 в Казахстане?',
      'Какие работы посвящены горению метана?',
      'Какие исследования посвящены распознаванию жестов рук?',
    ],
  },
  kk: {
    articles: ['метанның жануы', 'эпидемия', 'стартап'],
    journals: ['тюркология', 'геодезия', 'лингвистика'],
    authors: ['Жукабаева Тамара', 'Казамбаев Ильяс', 'Кассенов Ханат'],
    ask: [
      'COVID-19 эпидемиясы Қазақстанда қалай модельденген?',
      'Метанның жануын қай мақалалар сипаттайды?',
      'Қол қимылдарын тану қай жұмыстарда қарастырылған?',
    ],
  },
};

// Example queries for the advanced (Scopus-style) article search; shown in the help and the empty state.
// Same rule as the home examples: typed words are absent from eval/ (noEvalNames.test.js).
export const ADVANCED_EXAMPLES = [
  'TITLE-ABS-KEY("fiber optic") AND PUBYEAR > 2018',
  'TITLE(epidemic) AND NOT KEY(startup)',
  'LANGUAGE(kk) AND PUBYEAR > 2022',
];

// Sample inputs of the status check: an ISSN, a registry title and a journal that is not in the list.
// The whole text must be absent from the eval inputs (queries, pools, labels); registry_dump.json lists every registry title by design.
export const STATUS_SAMPLES = ['2707-9031', 'Gumilyov Journal of History', 'Quantum Gastronomy Letters'];
