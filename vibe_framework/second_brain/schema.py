from typing import Literal

EntityType = Literal[
    "PERSON",
    "PROJECT",
    "SYSTEM",
    "DATABASE",
    "ORGANIZATION",
    "TOPIC",
    "DOCUMENT",
    "TOOL",
]

RelationType = Literal[
    "LEADS",
    "USES",
    "BLOCKED_BY",
    "MANAGES",
    "REPORTS_TO",
    "MENTIONS",
    "BELONGS_TO",
    "AUTHORED",
    "RELATED_TO",
]

VALIDATION_SCHEMA = [
    ("PERSON", "LEADS", "PROJECT"),
    ("PROJECT", "USES", "DATABASE"),
    ("PROJECT", "USES", "TOOL"),
    ("PROJECT", "BLOCKED_BY", "SYSTEM"),
    ("PERSON", "MANAGES", "SYSTEM"),
    ("PERSON", "REPORTS_TO", "PERSON"),
    ("PERSON", "BELONGS_TO", "ORGANIZATION"),
    ("PERSON", "AUTHORED", "DOCUMENT"),
    ("DOCUMENT", "MENTIONS", "PROJECT"),
    ("DOCUMENT", "MENTIONS", "TOPIC"),
    ("TOPIC", "RELATED_TO", "TOPIC"),
]


def build_kg_extractor(
    strict: bool = True,
    max_triplets_per_chunk: int = 10,
    num_workers: int = 4,
):
    from llama_index.core import Settings
    from llama_index.core.indices.property_graph import SchemaLLMPathExtractor

    return SchemaLLMPathExtractor(
        llm=Settings.llm,
        possible_entities=EntityType,
        possible_relations=RelationType,
        kg_validation_schema=VALIDATION_SCHEMA,
        strict=strict,
        max_triplets_per_chunk=max_triplets_per_chunk,
        num_workers=num_workers,
    )
