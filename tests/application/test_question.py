"""The query written as a question. The markup is written by hand in the shape of Universal Dependencies,
so the test fixes the behaviour of the rule and says nothing about how the service marks such a sentence."""
from geosolver.analysis.extraction.conllu import ConlluReader
from geosolver.analysis.extraction.draft import ProblemDraft
from geosolver.analysis.extraction.mentions import MentionFinder
from geosolver.analysis.extraction.rules.query import QueryRule
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.analysis.formal.vocabulary import Vocabulary
from geosolver.ontology.ontology import Ontology

ROWS = (
    ("1", "Чому", "чому", "ADV", "2", "advmod"),
    ("2", "дорівнює", "дорівнювати", "VERB", "0", "root"),
    ("3", "периметр", "периметр", "NOUN", "2", "nsubj"),
    ("4", "трикутника", "трикутник", "NOUN", "3", "nmod"),
    ("5", "?", "?", "PUNCT", "2", "punct"),
)
CONLLU = "\n".join("\t".join((i, form, lemma, upos, "_", "_", head, rel, "_", "_"))
                   for i, form, lemma, upos, head, rel in ROWS)


def test_the_subject_of_the_question_is_the_query():
    schema = Ontology.load().schema
    lexicon = Lexicon.load(Vocabulary.load().units, schema)
    sentence = ConlluReader().read(CONLLU)[0]
    draft = ProblemDraft(lexicon, schema, {})
    QueryRule().apply(sentence, MentionFinder(lexicon, {}).find(sentence), draft)
    assert [(query.magnitude.element, query.magnitude.measure) for query in draft.queries] == [("T", "perimeter")]
