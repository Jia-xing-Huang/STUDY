# Backend - MVP AI Tutor and API Server

This folder contains the backend service for the MVP AI Tutor application.
It provides FastAPI endpoints to:

- parse PDF files into paragraph nodes
- enrich nodes with local `title` and `summary` fields
- generate local graph relationships (`edges`)
- generate Socratic questions from node text

---

## Initial Setup

1. Clone the repository

```bash
git clone https://github.com/ssamurai81/Agent_TA.git
cd Agent_TA/backend
```

2. Create a virtual environment

Windows:

```bash
python -m venv venv
```

macOS / Linux:

```bash
python3 -m venv venv
```

3. Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

macOS / Linux:

```bash
source venv/bin/activate
```

After activation, your prompt should show `(venv)`.

---

## Install Dependencies

With the virtual environment active, run:

```bash
pip install -r requirements.txt
```

---

## Running the Backend

```bash
uvicorn main:app --reload --port 8000
```

After running, open:

[http://localhost:8000/docs](http://localhost:8000/docs)

Swagger UI will display the available endpoints:

- `POST /api/upload` - upload a PDF and parse enriched graph data
- `POST /api/graph/preview` - preview graph generation from raw paragraphs without uploading a PDF
- `POST /api/ask` - generate AI Socratic questions from node text

---

## Graph Output

The PDF parser keeps the original full paragraph text for downstream AI question generation and adds local graph enrichment.

Each node includes:

- `id`
- `title`: a short concept-like label extracted locally from the paragraph
- `summary`: one or two key sentences extracted locally from the paragraph
- `content`: the full original paragraph text
- `page`
- `type`

Compatibility fields are also preserved for the existing frontend / caller flow:

- `label`
- `text`

The graph response also includes:

- `edges`: new heuristic relationships between nodes
- `links`: legacy sequential relationships kept for backward compatibility

---

## Edge Rules

Edges are generated locally without semantic API calls.

- `sequence`: created between consecutive nodes
- `related_to`: created when paragraphs share important overlapping terms
- `influences`: created when heading-like or numbered hierarchical structure suggests a parent-child relationship

---

## Example Response

```json
{
  "success": true,
  "graph_data": {
    "nodes": [
      {
        "id": "node_1",
        "title": "Heritage Visibility",
        "summary": "Heritage visibility and pedestrian density affect street-level exposure.",
        "content": "Heritage visibility and pedestrian density affect street-level exposure. Streets with active storefronts are more memorable and encourage walking.",
        "page": 1,
        "type": "paragraph",
        "label": "legacy_label_1",
        "text": "Heritage visibility and pedestrian density affect street-level exposure. Streets with active storefronts are more memorable and encourage walking."
      }
    ],
    "edges": [
      {
        "source": "node_1",
        "target": "node_2",
        "relation": "related_to"
      }
    ],
    "links": [
      {
        "source": "node_1",
        "target": "node_2",
        "type": "sequential"
      }
    ]
  }
}
```

---

## Preview Endpoint Example

Use `POST /api/graph/preview` when you want to test node enrichment without preparing a PDF file.

Example request body:

```json
{
  "paragraphs": [
    "Heritage visibility and pedestrian density affect street-level exposure. Streets with active storefronts are more memorable and encourage walking.",
    "Pedestrian density influences retail performance because visible activity attracts more visitors. Mixed-use corridors usually sustain longer dwell time."
  ]
}
```

You can also send:

```json
{
  "text": "Paragraph one...\n\nParagraph two..."
}
```

---

## Notes

- `content` is kept intact for AI question generation.
- Node `title`, `summary`, and `edges` are generated with local heuristics only.
- No API is used for summarization or relationship detection.
- `POST /api/ask` still uses the existing AI call flow and was not changed.
- Python 3.9+ is recommended for compatibility.
