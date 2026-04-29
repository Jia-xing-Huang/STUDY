import re
from collections import Counter
from typing import Dict, List, Optional

import pypdf


EN_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for",
    "from", "has", "have", "in", "into", "is", "it", "its", "of", "on", "or",
    "that", "the", "their", "this", "to", "was", "were", "will", "with",
}
EN_TITLE_BREAK_WORDS = {
    "affect", "affects", "because", "causes", "cause", "drive", "drives", "encourage",
    "encourages", "guide", "guides", "impact", "impacts", "improve", "improves",
    "increase", "increases", "include", "includes", "influence", "influences",
    "lead", "leads", "produce", "produces", "result", "results", "support", "supports",
}
EN_CONNECTORS = {"and", "or", "but"}
CN_STOPWORDS = {
    "一个", "一种", "一些", "主要", "以及", "但是", "作用", "使用", "可以", "因为", "因此",
    "如果", "对于", "并且", "形成", "影响", "我们", "所以", "进行", "通过", "需要", "这些",
    "这个", "这种", "相关", "具有", "包括", "其中", "内容", "节点", "段落",
}
SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[。！？!?；;])\s+|(?<=[.!?;])\s+|\n+")
ENGLISH_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z-]{2,}")
NUMBERING_PREFIX_RE = re.compile(r"^\s*((?:\d+\.)*\d+|[IVXLC]+|第[一二三四五六七八九十百千万]+[章节部分])[\s、.)-]*")


def normalize_text(text: str) -> str:
    text = (text or "").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n+", " ", text)
    return text.strip()


def split_page_into_paragraphs(text: str) -> List[str]:
    raw_blocks = re.split(r"\n\s*\n+", (text or "").replace("\r", "\n"))
    if len(raw_blocks) <= 1:
        raw_blocks = re.split(r"(?<=[。！？!?])\s*\n+", (text or "").replace("\r", "\n"))

    paragraphs: List[str] = []
    for block in raw_blocks:
        normalized = normalize_text(block)
        if normalized:
            paragraphs.append(normalized)
    return paragraphs


def split_into_sentences(text: str) -> List[str]:
    candidates = SENTENCE_BOUNDARY_RE.split(text.strip())
    sentences = [normalize_text(sentence) for sentence in candidates if normalize_text(sentence)]
    return sentences or ([normalize_text(text)] if normalize_text(text) else [])


def extract_english_tokens(text: str) -> List[str]:
    return [match.group(0).lower() for match in ENGLISH_TOKEN_RE.finditer(text)]


def extract_cjk_keywords(text: str) -> List[str]:
    chunks = re.findall(r"[\u4e00-\u9fff]{2,}", text)
    keywords: List[str] = []

    for chunk in chunks:
        if chunk in CN_STOPWORDS:
            continue
        if len(chunk) <= 6:
            keywords.append(chunk)
            continue

        seen = set()
        for size in (4, 3, 2):
            for index in range(0, len(chunk) - size + 1):
                token = chunk[index:index + size]
                if token in CN_STOPWORDS or token in seen:
                    continue
                keywords.append(token)
                seen.add(token)
                if len(seen) >= 3:
                    break
            if len(seen) >= 3:
                break

    return keywords


def extract_candidate_terms(text: str) -> List[str]:
    tokens: List[str] = []

    for token in extract_english_tokens(text):
        if token not in EN_STOPWORDS:
            tokens.append(token)

    for token in extract_cjk_keywords(text):
        tokens.append(token)

    return tokens


def build_document_frequency(paragraphs: List[str]) -> Counter:
    frequency = Counter()
    for paragraph in paragraphs:
        frequency.update(set(extract_candidate_terms(paragraph)))
    return frequency


def extract_keywords(text: str, document_frequency: Counter, limit: int = 5) -> List[str]:
    tokens = extract_candidate_terms(text)
    if not tokens:
        return []

    local_counts = Counter(tokens)
    first_position: Dict[str, int] = {}
    for index, token in enumerate(tokens):
        first_position.setdefault(token, index)

    ranked = sorted(
        local_counts,
        key=lambda token: (
            -(local_counts[token] / max(document_frequency.get(token, 1), 1)),
            -local_counts[token],
            first_position[token],
        ),
    )
    return ranked[:limit]


def normalize_title_phrase(text: str) -> str:
    text = re.sub(r"^[\W_]+|[\W_]+$", "", text.strip())
    if not text:
        return ""

    if re.search(r"[\u4e00-\u9fff]", text):
        return text[:16]

    words = text.split()
    return " ".join(words[:4]).title()


def extract_title(text: str, keywords: List[str]) -> str:
    sentences = split_into_sentences(text)
    first_sentence = sentences[0] if sentences else text
    first_clause = re.split(r"[，,、:：;；。.!?]", first_sentence, maxsplit=1)[0].strip()
    first_clause = re.sub(NUMBERING_PREFIX_RE, "", first_clause).strip()
    leading_words = []

    for word in re.findall(r"[A-Za-z][A-Za-z-]{1,}", first_clause):
        lowered = word.lower()
        if lowered in EN_TITLE_BREAK_WORDS:
            break
        if lowered in EN_CONNECTORS:
            if leading_words:
                break
            continue
        if lowered in EN_STOPWORDS:
            continue
        leading_words.append(word)
        if len(leading_words) >= 3:
            break

    if leading_words:
        return normalize_title_phrase(" ".join(leading_words[:2]))

    if 2 <= len(first_clause) <= 28:
        return normalize_title_phrase(first_clause)

    if keywords:
        title_tokens = [token for token in keywords if token.lower() not in EN_TITLE_BREAK_WORDS][:3]
        if not title_tokens:
            title_tokens = keywords[:3]
        if all(re.search(r"[\u4e00-\u9fff]", token) for token in title_tokens):
            return "".join(title_tokens[:2])[:16]
        return normalize_title_phrase(" ".join(title_tokens))

    fallback = normalize_title_phrase(first_sentence[:28])
    return fallback or "Untitled Node"


def sentence_score(sentence: str, keywords: List[str], keyword_weights: Dict[str, float], is_first: bool) -> float:
    score = 1.5 if is_first else 0.0
    lowered = sentence.lower()

    for keyword in keywords:
        if keyword.lower() in lowered or keyword in sentence:
            score += keyword_weights.get(keyword, 1.0)

    if any(marker in lowered for marker in ("therefore", "because", "important", "key", "result")):
        score += 0.8
    if any(marker in sentence for marker in ("因此", "所以", "关键", "重要", "导致")):
        score += 0.8

    return score


def extract_summary(text: str, keywords: List[str]) -> str:
    sentences = split_into_sentences(text)
    if not sentences:
        return ""
    if len(sentences) == 1:
        return sentences[0]

    keyword_weights = {keyword: 1.0 + (len(keywords) - index) * 0.2 for index, keyword in enumerate(keywords)}
    scored_sentences = [
        (sentence_score(sentence, keywords, keyword_weights, index == 0), index, sentence)
        for index, sentence in enumerate(sentences)
    ]

    selected = [sentences[0]]
    remaining = sorted(scored_sentences[1:], key=lambda item: (-item[0], item[1]))
    for _, _, sentence in remaining:
        if sentence not in selected:
            selected.append(sentence)
            break

    return " ".join(selected[:2]).strip()


def detect_hierarchy_info(text: str) -> Dict[str, Optional[object]]:
    stripped = text.strip()
    match = NUMBERING_PREFIX_RE.match(stripped)
    word_count = len(stripped.split())
    short_text = len(stripped) <= 40 or word_count <= 8
    heading_like = short_text and not re.search(r"[。！？!?]$", stripped)

    if match:
        prefix = match.group(1)
        if prefix.isdigit() or "." in prefix:
            level = prefix.count(".") + 1
        else:
            level = 1
        return {"is_heading": True, "prefix": prefix, "level": level}

    return {"is_heading": heading_like, "prefix": None, "level": 1 if heading_like else None}


def add_edge(edges: List[Dict[str, str]], seen: set, source: str, target: str, relation: str) -> None:
    if source == target:
        return
    key = (source, target, relation)
    if key in seen:
        return
    seen.add(key)
    edges.append({"source": source, "target": target, "relation": relation})


def build_edges(
    nodes: List[Dict[str, object]],
    keyword_map: Dict[str, List[str]],
    term_set_map: Dict[str, set],
) -> List[Dict[str, str]]:
    edges: List[Dict[str, str]] = []
    seen = set()

    for index in range(len(nodes) - 1):
        add_edge(edges, seen, nodes[index]["id"], nodes[index + 1]["id"], "sequence")

    hierarchy = [detect_hierarchy_info(str(node.get("content", ""))) for node in nodes]
    for index in range(len(nodes) - 1):
        current = hierarchy[index]
        following = hierarchy[index + 1]

        if current["is_heading"] and not following["is_heading"]:
            add_edge(edges, seen, nodes[index]["id"], nodes[index + 1]["id"], "influences")
            continue

        if current["prefix"] and following["prefix"]:
            current_prefix = str(current["prefix"])
            following_prefix = str(following["prefix"])
            if following_prefix.startswith(f"{current_prefix}.") or (
                following["level"] and current["level"] and following["level"] > current["level"]
            ):
                add_edge(edges, seen, nodes[index]["id"], nodes[index + 1]["id"], "influences")

    related_counts = Counter()
    for left_index, left_node in enumerate(nodes):
        left_keywords = set(keyword_map[left_node["id"]])
        if not left_keywords:
            continue

        pair_scores = []
        for right_index in range(left_index + 1, len(nodes)):
            right_node = nodes[right_index]
            right_keywords = set(keyword_map[right_node["id"]])
            if not right_keywords:
                continue

            overlap = left_keywords & right_keywords
            broad_overlap = term_set_map[left_node["id"]] & term_set_map[right_node["id"]]
            if len(overlap) >= 2 or len(broad_overlap) >= 2 or (
                len(broad_overlap) == 1 and right_index - left_index <= 2
            ):
                pair_scores.append((len(overlap) * 2 + len(broad_overlap), right_node["id"]))

        for _, target_id in sorted(pair_scores, reverse=True):
            if related_counts[left_node["id"]] >= 3 or related_counts[target_id] >= 3:
                continue
            add_edge(edges, seen, left_node["id"], target_id, "related_to")
            related_counts[left_node["id"]] += 1
            related_counts[target_id] += 1

    return edges


def build_graph_from_paragraphs(paragraph_items: List[Dict[str, object]]) -> Dict[str, List[Dict[str, object]]]:
    normalized_items: List[Dict[str, object]] = []
    for index, item in enumerate(paragraph_items, start=1):
        content = normalize_text(str(item.get("content", "")))
        if not content:
            continue

        normalized_items.append(
            {
                "id": item.get("id") or f"node_{index}",
                "content": content,
                "page": item.get("page"),
                "type": item.get("type") or "paragraph",
                "label": item.get("label"),
            }
        )

    paragraph_texts = [item["content"] for item in normalized_items]
    document_frequency = build_document_frequency(paragraph_texts)
    keyword_map: Dict[str, List[str]] = {}
    term_set_map: Dict[str, set] = {}
    nodes: List[Dict[str, object]] = []

    for index, item in enumerate(normalized_items, start=1):
        content = str(item["content"])
        keywords = extract_keywords(content, document_frequency)
        title = extract_title(content, keywords)
        summary = extract_summary(content, keywords)
        keyword_map[item["id"]] = keywords
        term_set_map[item["id"]] = set(extract_candidate_terms(content))

        node = {
            "id": item["id"],
            "title": title,
            "summary": summary,
            "content": content,
            "page": item.get("page"),
            "type": item.get("type") or "paragraph",
            # Keep legacy fields for existing callers/front-end compatibility.
            "label": item.get("label") or f"段落{index}",
            "text": content,
        }
        nodes.append(node)

    edges = build_edges(nodes, keyword_map, term_set_map)
    links = [
        {"source": nodes[index]["id"], "target": nodes[index + 1]["id"], "type": "sequential"}
        for index in range(len(nodes) - 1)
    ]

    return {"nodes": nodes, "edges": edges, "links": links}


def parse_pdf(file):
    pdf_reader = pypdf.PdfReader(file.file)
    paragraph_items: List[Dict[str, object]] = []

    for page_number, page in enumerate(pdf_reader.pages, start=1):
        page_text = page.extract_text() or ""
        for paragraph in split_page_into_paragraphs(page_text):
            paragraph_items.append(
                {
                    "id": f"node_{len(paragraph_items) + 1}",
                    "content": paragraph,
                    "page": page_number,
                    "type": "paragraph",
                }
            )

    return build_graph_from_paragraphs(paragraph_items)
