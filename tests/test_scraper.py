from scraper import Product, parse_products


SEARCH_HTML = """
<html><body>
  <div class="product-layout product-grid">
    <div class="product-thumb">
      <div class="image">
        <a href="/seagate-expansion-1tb.html">
          <img data-src="/image/seagate.jpg" alt="Seagate Expansion" />
        </a>
      </div>
      <div class="caption">
        <h4><a href="/seagate-expansion-1tb.html">Seagate Expansion 1TB</a></h4>
        <p class="price"><span class="price-old">₹5,000</span>
          <span class="price-new">₹4,250</span></p>
        <span class="stock-status">In Stock</span>
      </div>
      <button class="button-cart" onclick="cart.add('1')">Add to Cart</button>
    </div>
  </div>
  <div class="product-layout product-grid">
    <div class="product-thumb">
      <div class="image"><img src="https://cdn.example.com/wd.jpg" /></div>
      <h3><a href="https://mdcomputers.in/wd-elements-2tb.html">WD Elements 2TB</a></h3>
      <div class="price">₹6,999</div>
      <button class="button-cart disabled" disabled>Add to Cart</button>
    </div>
  </div>
</body></html>
"""


def test_parse_products_extracts_expected_fields():
    products = parse_products(SEARCH_HTML)

    assert products == [
        Product(
            name="Seagate Expansion 1TB",
            current_price="₹4,250",
            original_price="₹5,000",
            availability="In Stock",
            product_url="https://mdcomputers.in/seagate-expansion-1tb.html",
            image_url="https://mdcomputers.in/image/seagate.jpg",
        ),
        Product(
            name="WD Elements 2TB",
            current_price="₹6,999",
            original_price="",
            availability="Out of stock",
            product_url="https://mdcomputers.in/wd-elements-2tb.html",
            image_url="https://cdn.example.com/wd.jpg",
        ),
    ]


def test_parse_products_handles_empty_page():
    assert parse_products("<html><body><p>No products found.</p></body></html>") == []


def test_parse_current_mdcomputers_price_markup():
    html = """
    <div class="product-grid-item">
      <a class="product-image-link" href="/product/example-drive">
        <img src="/image/example.jpg" />
      </a>
      <h3 class="product-entities-title">
        <a href="/product/example-drive">Example External Drive</a>
      </h3>
      <span class="price">
        <span class="del"><span class="amount">₹10,000</span></span>
        <span class="ins"><span class="amount">₹9,140</span></span>
      </span>
      <button class="add-to-cart-loop" onclick="cart.add('42')">Add to Cart</button>
    </div>
    """

    [product] = parse_products(html)
    assert product.current_price == "₹9,140"
    assert product.original_price == "₹10,000"
    assert product.availability == "Available"
