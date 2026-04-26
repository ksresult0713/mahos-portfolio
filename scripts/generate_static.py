#!/usr/bin/env python3
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
PAGE_DIR = DATA_DIR / "page-views"
GENERATED_CSS_DIR = ROOT / "assets" / "generated"
STORAGE_PREFIX = "https://storage.googleapis.com/studio-design-asset-files/projects/YPqrd78kW5/"
UNSPLASH_FILE = "/assets/images/unsplash-photo-1487260211189-670c54da558d.jpg"

BRAND_ICONS = {
    "fa-instagram": '<svg viewBox="0 0 448 512" aria-hidden="true"><path fill="currentColor" d="M224.1 141c-63.6 0-114.9 51.3-114.9 114.9s51.3 114.9 114.9 114.9S339 319.5 339 255.9 287.7 141 224.1 141zm0 189.6c-41.1 0-74.7-33.5-74.7-74.7s33.5-74.7 74.7-74.7 74.7 33.5 74.7 74.7-33.6 74.7-74.7 74.7zm146.4-194.3c0 14.9-12 26.8-26.8 26.8-14.9 0-26.8-12-26.8-26.8s12-26.8 26.8-26.8 26.8 12 26.8 26.8zm76.1 27.2c-1.7-35.9-9.9-67.7-36.2-93.9S352.3 35.1 316.4 33.3C279.2 31.2 168.8 31.2 131.6 33.3 95.8 35 64 43.2 37.7 69.5S3.2 127.6 1.4 163.5c-2.1 37.2-2.1 147.6 0 184.8 1.7 35.9 9.9 67.7 36.2 93.9s58.1 34.5 93.9 36.2c37.2 2.1 147.6 2.1 184.8 0 35.9-1.7 67.7-9.9 93.9-36.2s34.5-58.1 36.2-93.9c2.1-37.2 2.1-147.5.1-184.8zM398.8 388c-7.8 19.6-22.9 34.7-42.6 42.6-29.5 11.7-99.5 9-132.1 9s-102.7 2.6-132.1-9c-19.6-7.8-34.7-22.9-42.6-42.6-11.7-29.5-9-99.5-9-132.1s-2.6-102.7 9-132.1c7.8-19.6 22.9-34.7 42.6-42.6 29.5-11.7 99.5-9 132.1-9s102.7-2.6 132.1 9c19.6 7.8 34.7 22.9 42.6 42.6 11.7 29.5 9 99.5 9 132.1s2.7 102.7-9 132.1z"/></svg>',
    "fa-x-twitter": '<svg viewBox="0 0 512 512" aria-hidden="true"><path fill="currentColor" d="M389.2 48h70.6L305.6 224.2 487 464H345L233.7 318.6 106.5 464H35.8l164.9-188.5L26.8 48h145.6l100.5 132.9L389.2 48zm-24.8 373.8h39.1L151.1 88h-42l255.3 333.8z"/></svg>',
}

SELF_CLOSING = {"img", "input"}
VALID_TAGS = {"a", "article", "button", "div", "footer", "form", "header", "input", "label", "main", "nav", "section", "span", "textarea"}


def load_json(path):
    return json.loads(path.read_text())


product = load_json(DATA_DIR / "index.json")
views = {
    page["uuid"]: load_json(PAGE_DIR / f"{page['uuid']}.json")
    for page in product["pages"]
}
pages_by_id = {page["id"]: page for page in product["pages"]}
modal_pages = [page for page in product["pages"] if page["type"] == "modal"]


def localize_image(src):
    if not src:
        return ""
    if src.startswith(STORAGE_PREFIX):
        return "/assets/images/" + src.rsplit("/", 1)[-1]
    if src.startswith("https://images.unsplash.com/"):
        return UNSPLASH_FILE
    return src


def href_for(path):
    if not path:
        return "#"
    if path.startswith("studio-"):
        return "#"
    if path.startswith("/") and "#" not in path and path != "/" and not path.endswith("/"):
        return path + "/"
    return path


def kebab(name):
    return re.sub(r"([A-Z])", r"-\1", name).lower()


def normalize_pseudo(key):
    return key.replace(":before", "::before").replace(":after", "::after").replace(":placeholderShown", ":placeholder-shown")


def css_decls(style):
    parts = []
    for key, value in style.items():
        if value is None or isinstance(value, (dict, list)):
            continue
        if key.startswith(("@", ":", "&")):
            continue
        parts.append(f"{kebab(key)}:{value};")
    return "".join(parts)


def nested_css_decls(style):
    parts = []
    for key, value in style.items():
        if value is None or isinstance(value, (dict, list)):
            continue
        if key.startswith(("@", "&")):
            continue
        parts.append(f"{kebab(key)}:{value};")
    return "".join(parts)


def collect_css(node, rules):
    uuid = node.get("uuid")
    selector = f".node-{uuid}"
    style = node.get("style") or {}
    content = node.get("content") or {}

    if content.get("type") == "image" and content.get("src"):
        src = html.escape(localize_image(content["src"]), quote=True)
        rules.append(f'{selector}::before{{background-image:url("{src}");}}')

    base = css_decls(style)
    if base:
        rules.append(f"{selector}{{{base}}}")

    for key, value in style.items():
        if not isinstance(value, dict) or key == "&appear":
            continue
        if key.startswith(":"):
            decls = nested_css_decls(value)
            if decls:
                rules.append(f"{selector}{normalize_pseudo(key)}{{{decls}}}")
        elif key in ("@mobile", "@tablet"):
            width = "540px" if key == "@mobile" else "840px"
            media_rules = []
            decls = css_decls(value)
            if decls:
                media_rules.append(f"{selector}{{{decls}}}")
            for nested_key, nested_value in value.items():
                if isinstance(nested_value, dict) and nested_key.startswith(":"):
                    nested = nested_css_decls(nested_value)
                    if nested:
                        media_rules.append(f"{selector}{normalize_pseudo(nested_key)}{{{nested}}}")
            if media_rules:
                rules.append(f"@media (max-width:{width}){{{''.join(media_rules)}}}")

    for child in node.get("children") or []:
        collect_css(child, rules)


def root_vars():
    color_vars = "".join(
        f"--s-color-{item['key']}:{item['value']};"
        for item in product.get("styleVars", {}).get("color", [])
    )
    font_vars = "".join(
        f"--s-font-{item['key']}:{item['value']};"
        for item in product.get("styleVars", {}).get("fontFamily", [])
    )
    return f":root{{{color_vars}{font_vars}}}"


def attrs_for(node, tag, content_type):
    attrs = {}
    attrs.update(node.get("attrs") or {})
    attrs["class"] = " ".join(classes_for(node, content_type))

    if node.get("id"):
        attrs["id"] = node["id"]

    link = node.get("link") or {}
    if link.get("path"):
        attrs["data-link-path"] = link["path"]
        attrs["href"] = href_for(link["path"])
        if link.get("newTab"):
            attrs["target"] = "_blank"
            attrs["rel"] = "noopener noreferrer"

    if content_type == "img":
        attrs["src"] = localize_image((node.get("content") or {}).get("src", ""))
        attrs["alt"] = ""
        attrs["loading"] = "lazy"
    elif content_type == "input":
        attrs["type"] = attrs.get("type") or "text"
    elif content_type == "checkbox":
        attrs["type"] = "checkbox"
    elif content_type == "button":
        attrs["type"] = "submit"
    elif content_type == "form":
        success = (node.get("content") or {}).get("formSuccessPageId", "")
        attrs["data-success-modal"] = success

    return attrs


def classes_for(node, content_type):
    classes = ["sd", "clone-node", f"node-{node['uuid']}"]
    if content_type == "text":
        classes.append("text")
    elif content_type == "image":
        classes.extend(["image", "image-bg"])
    elif content_type == "icon":
        classes.extend(["icon", "material-clone-icon"])
    elif content_type == "icon-brands":
        classes.extend(["icon", "brand-clone-icon"])
    elif content_type == "checkbox":
        classes.append("clone-checkbox")
    if (node.get("link") or {}).get("path"):
        classes.append("clone-link")
    return classes


def attrs_html(attrs):
    parts = []
    for key, value in attrs.items():
        if value is False or value is None:
            continue
        escaped_key = html.escape(str(key), quote=True)
        if value is True:
            parts.append(escaped_key)
        else:
            parts.append(f'{escaped_key}="{html.escape(str(value), quote=True)}"')
    return (" " + " ".join(parts)) if parts else ""


def tag_for(node, content_type):
    if (node.get("link") or {}).get("path"):
        return "a"
    if content_type == "img":
        return "img"
    if content_type in ("input", "checkbox"):
        return "input"
    if content_type == "textarea":
        return "textarea"
    if content_type == "button":
        return "button"
    if content_type == "form":
        return "form"
    tag = (node.get("tagName") or "div").lower()
    if tag == "<group>" or tag not in VALID_TAGS:
        return "div"
    return tag


def inner_html(node, content_type):
    data = (node.get("content") or {}).get("data", "")
    if content_type == "text":
        return data
    if content_type == "icon":
        return html.escape(data)
    if content_type == "icon-brands":
        return BRAND_ICONS.get(data, "")
    return ""


def render_node(node):
    content_type = (node.get("content") or {}).get("type", "")
    tag = tag_for(node, content_type)
    attrs = attrs_html(attrs_for(node, tag, content_type))

    if tag in SELF_CLOSING:
        return f"<{tag}{attrs}>"

    children = "".join(render_node(child) for child in node.get("children") or [])
    return f"<{tag}{attrs}>{inner_html(node, content_type)}{children}</{tag}>"


def styles_for(page):
    rules = [root_vars()]
    collect_css(views[page["uuid"]], rules)
    for modal_page in modal_pages:
        collect_css(views[modal_page["uuid"]], rules)
    return "\n".join(rules)


def css_filename(page):
    if page["id"] == "/":
        return "home.css"
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", page["id"]).strip("-") + ".css"


def css_href(page):
    return "/assets/generated/" + css_filename(page)


def write_page_css(page):
    GENERATED_CSS_DIR.mkdir(parents=True, exist_ok=True)
    (GENERATED_CSS_DIR / css_filename(page)).write_text(styles_for(page))


def modal_templates():
    pieces = []
    for modal_page in modal_pages:
        view = views[modal_page["uuid"]]
        pieces.append(f'<template id="modal-template-{html.escape(modal_page["id"], quote=True)}">{render_node(view)}</template>')
    return "\n".join(pieces)


def page_html(page):
    title = page.get("head", {}).get("title") or "佐藤真歩|Portfolio Site"
    description = page.get("head", {}).get("meta", {}).get("description") or "Webデザイナーの佐藤真歩と申します。個人事業主様などのデザイン制作を行なっています。"
    view = views[page["uuid"]]
    return f'''<!DOCTYPE html>
<html lang="ja">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(description, quote=True)}">
    <meta property="og:site_name" content="事業用サイト">
    <meta property="og:title" content="{html.escape(title, quote=True)}">
    <meta property="og:description" content="{html.escape(description, quote=True)}">
    <meta property="og:type" content="website">
    <meta name="format-detection" content="telephone=no,email=no,address=no">
    <link rel="stylesheet" href="/assets/vendor/entry.C0E92ihM.css">
    <link rel="stylesheet" href="/assets/site.css">
    <link rel="stylesheet" href="{css_href(page)}">
  </head>
  <body>
    <main id="app" class="studio-clone" aria-live="polite">
      <div class="studio-page">{render_node(view)}</div>
    </main>
    <div id="modal-root"></div>
    {modal_templates()}
    <script src="/assets/site.js?v=static-20260426"></script>
  </body>
</html>
'''


def output_path(page):
    if page["id"] == "/":
        return ROOT / "index.html"
    return ROOT / page["id"] / "index.html"


def main():
    for page in product["pages"]:
        if page["type"] != "page":
            continue
        write_page_css(page)
        target = output_path(page)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_html(page))


if __name__ == "__main__":
    main()
