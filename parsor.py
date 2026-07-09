import json
import re
from pathlib import Path
from parsel import Selector


def extract_gb_raw_data(html):
    selector = Selector(text=html)
    script_text = selector.xpath(
        "//script[contains(text(), 'Promise.all([')]/text()"
    ).get()

    if script_text is None:
        return None

    match = re.search(r"hits\s*:\s*\[", script_text)
    if match is None:
        return None

    # position right after "hits" and its colon, at the opening '['
    start_index = match.end() - 1

    end_index = find_matching_bracket(script_text, start_index)
    if end_index == -1:
        return None

    raw_array_text = script_text[start_index : end_index + 1]
    fixed_text = fix_js_object_to_json(raw_array_text)

    hits_data = json.loads(fixed_text)
    return hits_data


def find_matching_bracket(text, start_index):
    depth = 0
    index = start_index
    while index < len(text):
        char = text[index]
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def fix_js_object_to_json(text):
    # quote unquoted object keys: dsm: -> "dsm":
    fixed_text = re.sub(r"([{,]\s*)([a-zA-Z_$][a-zA-Z0-9_$]*)\s*:", r'\1"\2":', text)
    return fixed_text


def parse_product(hits_data, in_stock_only=True):
    products = []
    base_url = "https://www.decathlon.in"

    for group in hits_data:
        in_stock = group.get("inStock")

        if in_stock_only and not in_stock:
            continue

        product_list = group.get("products", [])

        for item in product_list:
            price_info = item.get("price", {})
            model_id = item.get("modelId")
            slug = item.get("slug")

            product = {
                "in_stock": in_stock,
                "model_id": model_id,
                "brand": item.get("brand"),
                "name": item.get("productName"),
                "product_url": (
                    f"{base_url}/p/{model_id}/{slug}" if model_id and slug else None
                ),
                "image": item.get("image"),
                "rating": item.get("rating"),
                "reviews": item.get("reviews"),
                "color_code": item.get("colorCode"),
                "selling_price": price_info.get("sellingPrice"),
                "mrp": price_info.get("mrp"),
                "discount": price_info.get("discount"),
                "stickers": item.get("stickers", []),
                "is_express_eligible": item.get("isExpressEligible"),
            }
            products.append(product)
    return products


def process_html_file(html_file, output_dir):
    html = html_file.read_text(encoding="utf-8")

    gb_raw_data = extract_gb_raw_data(html)
    if gb_raw_data is None:
        print(f"[SKIP] {html_file.name}: could not find hits data in script tag")
        return

    products = parse_product(gb_raw_data)

    output_file = output_dir / f"{html_file.stem}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=4, ensure_ascii=False)

    print(f"[OK] {html_file.name} -> {output_file.name} ({len(products)} products)")


def main():
    input_dir = Path(r"C:\Users\parth.khatri\Desktop\github\decathlon")
    output_dir = input_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    html_files = sorted(input_dir.glob("*.html"))
    if not html_files:
        print(f"No .html files found in {input_dir}")
        return

    for html_file in html_files:
        process_html_file(html_file, output_dir)


if __name__ == "__main__":
    main()