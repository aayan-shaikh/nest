import os
from functions import static_to_public, generate_page


def main():
    # Copy static into public (your function resets public)
    static_to_public()

    # Paths
    project_root = os.path.dirname(os.path.dirname(__file__))
    content_dir = os.path.join(project_root, "content")
    template_path = os.path.join(project_root, "template.html")
    public_dir = os.path.join(project_root, "public")

    # Walk content and generate each index.md into the mirrored public path
    for root, _, files in os.walk(content_dir):
        for name in files:
            if name.lower() != "index.md":
                continue
            from_path = os.path.join(root, name)
            rel_dir = os.path.relpath(root, content_dir)  # e.g., "blog/glorfindel"
            out_dir = os.path.join(public_dir, rel_dir)
            os.makedirs(out_dir, exist_ok=True)
            dest_path = os.path.join(out_dir, "index.html")
            generate_page(from_path, template_path, dest_path)


if __name__ == "__main__":
    main()
