from typing import List, Optional, Dict


class HTMLNode:
    def __init__(
        self,
        tag: Optional[str] = None,
        value: Optional[str] = None,
        children: Optional[List["HTMLNode"]] = None,
        props: Optional[Dict[str, str]] = None,
    ):
        self.tag = tag
        self.value = value
        self.children = children
        self.props = props or {}

    def to_html(self) -> str:
        raise NotImplementedError()

    def props_to_html(self) -> str:
        if not self.props:
            return ""
        return "".join(f' {k}="{v}"' for k, v in self.props.items())

    def __repr__(self):
        return f"HTMLNode({self.tag}, {self.value}, {self.children}, {self.props})"


class LeafNode(HTMLNode):
    def __init__(self, tag: Optional[str], value: Optional[str], props=None):
        super().__init__(tag=tag, value=value, children=None, props=props)

    def to_html(self) -> str:
        # Raw text
        if self.tag is None:
            return "" if self.value is None else str(self.value)

        # Void/self-closing elements
        void_elements = {"img", "br", "hr", "meta", "link", "input"}
        if self.tag in void_elements:
            return f"<{self.tag}{self.props_to_html()}/>"
        inner = "" if self.value is None else str(self.value)
        return f"<{self.tag}{self.props_to_html()}>{inner}</{self.tag}>"


class ParentNode(HTMLNode):
    def __init__(self, tag: str, children: List[HTMLNode], props=None):
        super().__init__(tag=tag, value=None, children=children, props=props)

    def to_html(self) -> str:
        if not self.tag:
            raise ValueError("ParentNode must have a tag")
        inner = "".join(child.to_html() for child in (self.children or []))
        return f"<{self.tag}{self.props_to_html()}>{inner}</{self.tag}>"
