import csv
from datetime import datetime
import json
import re
import time
from scrapy.selector import Selector
from seleniumbase import Driver


class EmeroScraper:
    """Scrapes product categories, URLs, specifications, and variants from emero.de."""

    def __init__(self, links_csv="Emero_de_links.csv", batch_size=100):
        self.links_csv = links_csv
        self.batch_size = batch_size
        self.count = 0
        self.output_data = []
        self.links = {}
        self.driver = None

    def start(self):
        self.driver = Driver(uc=True)

    def close(self):
        if self.driver:
            self.driver.quit()
            self.driver = None

    def target_url(self, url):
        self.start()
        try:
            print("Main link:", url)
            self.driver.open(url)
            time.sleep(10)

            html = self.driver.page_source
            resp = Selector(text=html)
            all_category_links = resp.xpath(
                "//li[contains(@class,'c-megamenu__item is-dropdown-submenu-parent opens-right')]/a/@href"
            ).getall()
            for link in all_category_links:
                full_link = "https://www.emero.de" + str(link)
                if "brands" not in full_link:
                    print("Current scraping URL:", full_link)
                    self.next_page(full_link)
                    self.extract_sub_categories(full_link)
        finally:
            self.close()

    def extract_sub_categories(self, url):
        match = re.search(r"\/([A-Za-z0-9-]*)\.html", str(url))
        if not match:
            return
        name = match.group(1).replace("-", " ").title()
        print("Extracted main link:", url, "| Name:", name)

        if not self.links or url not in self.links.values():
            self.links[name] = url
            self.driver.open(url)
            time.sleep(5)

        html = self.driver.page_source
        resp = Selector(text=html)
        all_category_links = resp.xpath(
            '//a[@class="c-category-menu__item-default"]/@href'
        ).getall()
        for link in all_category_links:
            sub_match = re.search(r"\/([A-Za-z0-9-]*)\.html", str(link))
            if not sub_match:
                continue
            sub_name = sub_match.group(1).replace("-", " ").title()
            full_link = "https://www.emero.de" + str(link)
            print("Extracted subcategory link:", full_link)

            if full_link not in self.links.values():
                self.links[sub_name] = full_link
                self.extract_sub_categories(full_link)

    def save_links_to_csv(self, output_file="categories.csv"):
        with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["Name", "Link"])
            for name, link in self.links.items():
                writer.writerow([name, link])

    def next_page(self, page_url):
        self.driver.open(page_url)
        time.sleep(5)
        html = self.driver.page_source
        resp = Selector(text=html)
        self.link_scrap(resp)

        next_button = resp.xpath(
            '//a[@class="c-ajax-pagination__next "]/@href'
        ).extract_first()
        print("\nNext Button:", next_button, "\n")
        if next_button:
            next_url = "https://www.emero.de" + str(next_button).strip()
            self.next_page(next_url)

    def link_scrap(self, resp):
        product_links = resp.xpath('//a[@class="c-product-tile__link"]/@href').getall()
        for product_path in product_links:
            product_url = "https://www.emero.de" + str(product_path)
            print("Saving link:", product_url)
            with open(self.links_csv, "a", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([product_url])

    def run_main(self):
        with open(self.links_csv, "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                if not row:
                    continue
                link = row[0].strip()
                if not link:
                    continue
                print("Currently scraping:", link)
                self.start()
                try:
                    self.driver.open(link)
                    time.sleep(5)
                    self.scrap(link)
                finally:
                    self.close()

        if self.output_data:
            self._flush_batch()

    def _parse_variant_details(self, resp):
        description_parts = resp.xpath(
            '//div[@id="product_details"]//div[@class="small-12  small-order-2 large-order-1 columns"]'
            '/div[@class="o-pseudo-h3 margin-bottom-2" or @class="margin-bottom-2 margin-top-1"]//text()'
        ).getall()
        description = "".join(
            item.strip() for item in description_parts if item.strip()
        ).strip()

        specification = {}
        specs = resp.xpath('//dl[@class="c-definition-list c-definition-list--light column"]')
        for spec in specs:
            key = spec.xpath("normalize-space(.//dt/text())").extract_first()
            value = spec.xpath("normalize-space(.//dd/text())").extract_first()
            if key:
                specification[key] = value

        item_number = resp.xpath(
            'normalize-space(//div[@id="js-product"]/@data-art-id)'
        ).extract_first()
        color = resp.xpath(
            'normalize-space(//div[contains(text(),"Colour:")]/following-sibling::div//span/text())'
        ).extract_first()
        if not color:
            color = resp.xpath(
                'normalize-space(//div[contains(text(),"Colour")]/following-sibling::div//span/text())'
            ).extract_first()

        active_price = resp.xpath(
            'normalize-space(//div[@id="js-product"]/@data-price)'
        ).extract_first()
        regular_price_dollar = resp.xpath(
            'normalize-space(//strike[@class="c-price-block__price--strikethrough"]/text()[1])'
        ).extract_first()
        if regular_price_dollar:
            regular_price_cents = resp.xpath(
                'normalize-space(//strike[@class="c-price-block__price--strikethrough"]/sup/text())'
            ).extract_first()
            regular_price = (
                str(regular_price_dollar).replace(",", "")
                + "."
                + str(regular_price_cents)
            )
        else:
            regular_price = active_price

        variant_name = resp.xpath(
            'normalize-space(//div[@id="js-product"]/@data-product-name)'
        ).extract_first()
        img_src = resp.xpath('//img[@class="c-thumbnail-grid__image"]/@src').getall()

        return {
            "sku": item_number,
            "Name": variant_name,
            "price": active_price,
            "currency": "EUR",
            "oldPrice": regular_price,
            "properties": {"": specification},
            "images": img_src,
            "params": {"Colour": color, "ItemNumber": item_number},
            "description": description,
        }

    def scrap(self, link):
        html = self.driver.page_source
        resp = Selector(text=html)

        name = resp.xpath("normalize-space(//h1/span/text())").extract_first()
        brand = resp.xpath(
            'normalize-space(//div[@id="js-product"]/@data-manufacturer-name)'
        ).extract_first()

        rubrics = []
        parent_url = None
        breadcrumbs = resp.xpath(
            '//li[@class="c-breadcrumb__item show-for-medium"]/span[@property="itemListElement"]/a/span'
        )
        for bd in breadcrumbs:
            breadcrumb_name = bd.xpath(".//text()").extract_first()
            breadcrumb_url = bd.xpath(".//parent::a/@href").extract_first()
            rubrics.append(
                {
                    "id": breadcrumb_url,
                    "name": breadcrumb_name,
                    "parentId": parent_url,
                }
            )
            parent_url = breadcrumb_url

        variations_en = [self._parse_variant_details(resp)]

        total_variants_check = resp.xpath(
            'normalize-space(//li[contains(@id,"option") and @class="option-title "])'
        ).extract_first()
        total_variants = resp.xpath(
            '//li[@class="option-title "]/@data-value'
        ).getall()
        print("Total length of variants:", len(total_variants))
        self.close()

        if total_variants_check:
            for variant_value in total_variants:
                variant_search_url = (
                    "https://www.emero.de/en/catalogsearch/?q=" + str(variant_value)
                )
                print("Search variant URL:", variant_search_url)
                self.start()
                try:
                    self.driver.open(variant_search_url)
                    time.sleep(5)
                    search_resp = Selector(text=self.driver.page_source)
                    variant_href = search_resp.xpath(
                        '//a[@class="c-product-tile__link"]/@href'
                    ).extract_first()
                    if variant_href:
                        variant_url = "https://www.emero.de/en" + str(variant_href)
                        self.driver.open(variant_url)
                        time.sleep(5)
                        variant_resp = Selector(text=self.driver.page_source)
                        variations_en.append(self._parse_variant_details(variant_resp))
                finally:
                    self.close()

        data = {
            "name": name,
            "brand": brand,
            "externalId": link,
            "variations": variations_en,
            "import_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "rubrics": rubrics,
        }

        self.output_data.append(data)
        self.count += 1
        print("Records buffered:", self.count)

        if self.count >= self.batch_size:
            self._flush_batch()

    def _flush_batch(self):
        filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S.json")
        with open(filename, "w", encoding="utf-8") as outfile:
            json.dump(self.output_data, outfile, indent=4)
        print("-" * 67)
        print("Successfully saved JSON batch:", filename)
        print("-" * 67)
        self.output_data = []
        self.count = 0


if __name__ == "__main__":
    scraper = EmeroScraper()
    # Step 1 (optional): Crawl categories and collect product URLs into Emero_de_links.csv
    # scraper.target_url("https://www.emero.de/en/")
    # scraper.save_links_to_csv()

    # Step 2: Scrape product pages and variants from Emero_de_links.csv into JSON batches
    scraper.run_main()
