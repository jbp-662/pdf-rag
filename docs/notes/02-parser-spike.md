# 02 · Choosing a PDF parser

Decision: [ADR-001](../adr/001-pdf-parser.md). Evidence: [the spike](../../spikes/parser_comparison/README.md).

## Ideas worth knowing

- **A PDF is drawing instructions, not a document.** It says "draw these glyphs at these coordinates". The
  *text layer* is extra information mapping glyphs to characters. Words, lines, paragraphs, tables and
  reading order are all *guessed* by the parser. That is why parsers disagree.
- **Text drawn as shapes.** When a browser prints a web page to PDF, some fonts can be saved as outlines
  (vector curves). They look like text but have no text layer, so only OCR can read them. That is what
  happened to every defined term in the credit-risk regulation. We found it by counting fonts (only one
  regular font on a page full of bold words) and curves (599 on one page), then rendering the page to look.
- **OCR is a trade-off, not a fix.** It reads pixels, so it can recover anything visible, but it also makes
  errors a text layer never makes: "LFI" → "LFl". Rule: trust the text layer where it exists, OCR only what is missing.
- **Layout models.** Docling runs an object-detection model (like detecting cars in a photo, but detecting
  headings, paragraphs, tables, page headers) and then orders those regions. That is how it drops
  "CBUAE Classification: Public" and fixes reading order.
- **Table structure models.** TableFormer predicts rows, columns and cell spans from the table image, so a
  multi-line cell stays one cell. Plain extraction reads line by line across the page and mixes neighbouring cells.
- **Spike.** Short, throwaway code to answer one question with evidence. Its product is the ADR, not the code.
  Automatic checks keep it honest; reading the outputs catches what the checks miss.
- **Pickle is code.** PyTorch's old model format is a Python pickle, and unpickling can run any code.
  PyTorch now refuses such files by default (`weights_only=True`). The right response was to choose a backend
  with a safe format (ONNX), not to switch the protection off.

## Can I explain?

1. Why did every text parser miss "Bank:" and "CCO:"? How did we prove it?
2. Why not just run OCR on every page? Give the concrete example from our data.
3. What does "targeted OCR" do, step by step? What is its known artefact?
4. Why does a plain text extractor break tables with multi-line cells?
5. What is a layout model, and which two problems did it solve for us?
6. What did the PyTorch `weights_only` error mean, and why was installing ONNX Runtime the right fix?
7. What does Docling cost us (size, speed)? How do the background worker and the fast first pass hide that cost from the user?
8. Why are trial dependencies in a separate `spike` group?
