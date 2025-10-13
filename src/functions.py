import os
import shutil
import re
from htmlnode import ParentNode, LeafNode, HTMLNode
from textnode import TextNode, TextType, BlockType


def text_node_to_html_node(text_node: TextNode) -> HTMLNode:
    if text_node.text_type == TextType.TEXT:
        return LeafNode(None, text_node.text)
    if text_node.text_type == TextType.BOLD:
        return LeafNode("b", text_node.text)
    if text_node.text_type == TextType.ITALIC:
        return LeafNode("i", text_node.text)
    if text_node.text_type == TextType.CODE:
        return LeafNode("code", text_node.text)
    if text_node.text_type == TextType.LINK:
        return LeafNode("a", text_node.text, {"href": text_node.url})
    if text_node.text_type == TextType.IMAGE:
        return LeafNode("img", None, {"src": text_node.url, "alt": text_node.text})
    raise ValueError("Unknown text type")


def split_nodes_delimiter(old_nodes, delimiter, text_type):
    new_nodes = []
    for old_node in old_nodes:
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
            continue

        parts = old_node.text.split(delimiter)
        if len(parts) % 2 == 0:
            raise Exception(
                f"Unmatched {delimiter} delimiters found in text: '{old_node.text}'"
            )
        for i, piece in enumerate(parts):
            if i % 2 == 0:
                if piece:
                    new_nodes.append(TextNode(piece, TextType.TEXT))
            else:
                if piece:
                    new_nodes.append(TextNode(piece, text_type))
    return new_nodes


def extract_markdown_images(text):
    return re.findall(r"!\[([^\[\]]*)\]\(([^\(\)]*)\)", text)


def extract_markdown_links(text):
    return re.findall(r"\[([^\[\]]*)\]\(([^\(\)]*)\)", text)


def split_nodes_image(old_nodes):
    new_nodes = []

    def process_remaining_text(text):
        if text == "":
            return
        images = extract_markdown_images(text)
        if not images:
            new_nodes.append(TextNode(text, TextType.TEXT))
            return

        alt, url = images[0]
        pattern = f"![{alt}]({url})"
        before, after = text.split(pattern, 1)

        if before:
            new_nodes.append(TextNode(before, TextType.TEXT))
        new_nodes.append(TextNode(alt, TextType.IMAGE, url))
        process_remaining_text(after)

    for old_node in old_nodes:
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
        else:
            process_remaining_text(old_node.text)

    return new_nodes


def split_nodes_link(old_nodes):
    new_nodes = []

    def process_remaining_text(text):
        if text == "":
            return
        links = extract_markdown_links(text)
        if not links:
            new_nodes.append(TextNode(text, TextType.TEXT))
            return

        txt, url = links[0]
        pattern = f"[{txt}]({url})"
        before, after = text.split(pattern, 1)

        if before:
            new_nodes.append(TextNode(before, TextType.TEXT))
        new_nodes.append(TextNode(txt, TextType.LINK, url))
        process_remaining_text(after)

    for old_node in old_nodes:
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
        else:
            process_remaining_text(old_node.text)

    return new_nodes


def text_to_textnodes(text):
    nodes = [TextNode(text, TextType.TEXT)]
    nodes = split_nodes_image(nodes)
    nodes = split_nodes_link(nodes)
    nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)
    nodes = split_nodes_delimiter(nodes, "**", TextType.BOLD)
    nodes = split_nodes_delimiter(nodes, "_", TextType.ITALIC)
    return nodes


def text_to_children(text):
    text_nodes = text_to_textnodes(text)
    children = [text_node_to_html_node(n) for n in text_nodes]
    cleaned = []
    for c in children:
        if isinstance(c, LeafNode):
            val = getattr(c, "value", None)
            # Keep void elements like img; they have value None but valid tag
            if c.tag is None and (val is None or val == ""):
                continue
        cleaned.append(c)
    return cleaned


def markdown_to_blocks(markdown):
    raw_blocks = re.split(r"\n\s*\n", markdown.strip("\n"))
    blocks = [b.strip() for b in raw_blocks if b.strip() != ""]
    return blocks


def _is_code_block(block: str) -> bool:
    b = block.strip()
    return b.startswith("```") and b.endswith("```")


def _is_heading(block: str) -> bool:
    first_line = block.splitlines()[0] if block else ""
    return bool(re.match(r"^(#{1,6})\s+.+", first_line))


def _is_quote_block(block: str) -> bool:
    lines = [ln for ln in block.splitlines() if ln.strip() != ""]
    if not lines:
        return False
    return all(ln.lstrip().startswith(">") for ln in lines)


def _is_unordered_list(block: str) -> bool:
    lines = [ln for ln in block.splitlines() if ln.strip() != ""]
    if not lines:
        return False
    return all(re.match(r"^\s*[-*]\s+.+", ln) for ln in lines)


def _is_ordered_list(block: str) -> bool:
    lines = [ln for ln in block.splitlines() if ln.strip() != ""]
    if not lines:
        return False
    return all(re.match(r"^\s*\d+\.\s+.+", ln) for ln in lines)


def block_to_block_type(markdown):
    if _is_code_block(markdown):
        return BlockType.CODE
    if _is_heading(markdown):
        return BlockType.HEADING
    if _is_quote_block(markdown):
        return BlockType.QUOTE
    if _is_unordered_list(markdown):
        return BlockType.UNORDERED_LIST
    if _is_ordered_list(markdown):
        return BlockType.ORDERED_LIST
    return BlockType.PARAGRAPH


def _render_heading(block: str) -> ParentNode:
    first_line = block.splitlines()[0]
    m = re.match(r"^(#{1,6})\s+(.*)$", first_line)
    if not m:
        return ParentNode("p", children=text_to_children(block.replace("\n", " ")))
    level = len(m.group(1))
    text = m.group(2).strip()
    tag = f"h{level}"
    return ParentNode(tag, children=text_to_children(text))


def _render_paragraph(block: str) -> ParentNode:
    text = " ".join(line.strip() for line in block.splitlines())
    return ParentNode("p", children=text_to_children(text))


def _render_code(block: str) -> ParentNode:
    body = block.strip()
    assert body.startswith("```") and body.endswith("```")
    inner = body[3:]
    if "\n" in inner:
        first_nl = inner.find("\n")
        # language is inner[:first_nl] (unused)
        inner_text = inner[first_nl + 1 : -3]
    else:
        inner_text = ""
    code_leaf = LeafNode("code", inner_text)
    return ParentNode("pre", children=[code_leaf])


def _render_quote(block: str) -> ParentNode:
    cleaned_lines = []
    for ln in block.splitlines():
        if ln.strip() == "":
            continue
        ln = ln.lstrip()
        if ln.startswith(">"):
            ln = ln[1:]
            if ln.startswith(" "):
                ln = ln[1:]
        cleaned_lines.append(ln)
    text = " ".join(cleaned_lines).strip()
    return ParentNode("blockquote", children=text_to_children(text))


def _render_unordered_list(block: str) -> ParentNode:
    items = []
    for ln in block.splitlines():
        if ln.strip() == "":
            continue
        m = re.match(r"^\s*[-*]\s+(.*)$", ln)
        if not m:
            continue
        item_text = m.group(1)
        items.append(ParentNode("li", children=text_to_children(item_text)))
    return ParentNode("ul", children=items)


def _render_ordered_list(block: str) -> ParentNode:
    items = []
    for ln in block.splitlines():
        if ln.strip() == "":
            continue
        m = re.match(r"^\s*\d+\.\s+(.*)$", ln)
        if not m:
            continue
        item_text = m.group(1)
        items.append(ParentNode("li", children=text_to_children(item_text)))
    return ParentNode("ol", children=items)


def markdown_to_html_node(markdown):
    blocks = markdown_to_blocks(markdown)
    children = []

    for block in blocks:
        btype = block_to_block_type(block)
        if btype == BlockType.HEADING:
            node = _render_heading(block)
        elif btype == BlockType.CODE:
            node = _render_code(block)
        elif btype == BlockType.QUOTE:
            node = _render_quote(block)
        elif btype == BlockType.UNORDERED_LIST:
            node = _render_unordered_list(block)
        elif btype == BlockType.ORDERED_LIST:
            node = _render_ordered_list(block)
        else:
            node = _render_paragraph(block)
        children.append(node)

    return ParentNode("div", children=children)


def static_to_public():
    static_path = "/Users/aayanshaikh/Code/learning/nest-ssg/static"
    public_path = "/Users/aayanshaikh/Code/learning/nest-ssg/public"
    if os.path.exists(public_path):
        shutil.rmtree(public_path)
    shutil.copytree(src=static_path, dst=public_path, dirs_exist_ok=True)


def extract_title(markdown):
    for line in markdown.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    raise Exception("No Title Found. No '# '")


def generate_page(from_path, template_path, dest_path):
    print(f"Generating page from {from_path} to {dest_path} using {template_path}")
    with open(from_path, "r") as f:
        markdown_file = f.read()
    with open(template_path, "r") as f:
        template = f.read()

    html = markdown_to_html_node(markdown_file).to_html()
    title = extract_title(markdown_file)

    rendered = template.replace("{{ Title }}", title).replace("{{ Content }}", html)
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(dest_path, "w") as f:
        f.write(rendered)
