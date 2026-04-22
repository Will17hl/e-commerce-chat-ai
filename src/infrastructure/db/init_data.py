from sqlalchemy.orm import Session

from src.infrastructure.db.models import ProductModel


def load_initial_data(session: Session) -> None:
    if session.query(ProductModel).count() > 0:
        return

    products = [
        ProductModel(
            name="Nike Air Zoom Pegasus 40",
            brand="Nike",
            category="Running",
            size="42",
            color="Negro",
            price=129.99,
            stock=12,
            description="Zapatilla de running ligera con gran amortiguacion.",
        ),
        ProductModel(
            name="Adidas Ultraboost Light",
            brand="Adidas",
            category="Running",
            size="41",
            color="Blanco",
            price=179.99,
            stock=8,
            description="Tenis premium para correr con retorno de energia.",
        ),
        ProductModel(
            name="Puma Suede Classic",
            brand="Puma",
            category="Casual",
            size="40",
            color="Azul",
            price=84.50,
            stock=15,
            description="Modelo iconico para uso diario con acabado de gamuza.",
        ),
        ProductModel(
            name="Reebok Club C 85",
            brand="Reebok",
            category="Casual",
            size="39",
            color="Blanco",
            price=74.99,
            stock=10,
            description="Estilo retro y comodo para outfits casuales.",
        ),
        ProductModel(
            name="Clarks Tilden Walk",
            brand="Clarks",
            category="Formal",
            size="43",
            color="Cafe",
            price=119.00,
            stock=6,
            description="Zapato formal elegante para oficina y eventos.",
        ),
        ProductModel(
            name="Cole Haan Oxford Grand",
            brand="Cole Haan",
            category="Formal",
            size="42",
            color="Negro",
            price=199.99,
            stock=4,
            description="Zapato Oxford con diseno sofisticado y comodo.",
        ),
        ProductModel(
            name="New Balance 574 Core",
            brand="New Balance",
            category="Casual",
            size="41",
            color="Gris",
            price=89.99,
            stock=11,
            description="Silueta clasica versatil con excelente comodidad.",
        ),
        ProductModel(
            name="Asics Gel-Kayano 30",
            brand="Asics",
            category="Running",
            size="44",
            color="Azul Marino",
            price=189.00,
            stock=7,
            description="Soporte y estabilidad para entrenamientos intensos.",
        ),
        ProductModel(
            name="Vans Old Skool",
            brand="Vans",
            category="Casual",
            size="40",
            color="Negro",
            price=69.99,
            stock=18,
            description="Clasico urbano con suela vulcanizada resistente.",
        ),
        ProductModel(
            name="Ecco Helsinki 2",
            brand="Ecco",
            category="Formal",
            size="43",
            color="Negro",
            price=159.90,
            stock=5,
            description="Zapato formal de cuero con enfoque en comodidad.",
        ),
    ]

    session.add_all(products)
    session.commit()
