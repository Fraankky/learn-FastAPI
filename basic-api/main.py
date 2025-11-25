from typing import Annotated, Optional

from fastapi import FastAPI, HTTPException, Path, Query, status
from pydantic import BaseModel, Field

in_memory_products_db = {
    101: {
        "id": 101,
        "name": "iPhone 13",
        "price": 999.99,
        "description": "The latest iPhone model",
        "tax": None,
        "is_available": True,
    },
    102: {
        "id": 102,
        "name": "Samsung Galaxy S21",
        "price": 799.99,
        "description": "The latest Samsung Galaxy model",
        "tax": None,
        "is_available": True,
    },
}
next_product_id = 103

in_memory_users_db = {
    101: {"id": 101, "name": "John Doe", "email": "john@example.com"},
    102: {"id": 102, "name": "Jane Doe", "email": "jane@example.com"},
}
next_user_id = 103


class ProductInput(BaseModel):
    name: str = Field(..., min_length=3, max_length=30, description="Product name")
    description: Optional[str] = Field(None, max_length=250, description="Product description")
    price: float = Field(..., gt=0, description="Product price must be greater than 0")
    tax: Optional[float] = Field(None, ge=0, le=100, description="Product tax must be between 0 and 100")
    is_available: bool = Field(True, description="Product availability")
    tags: list[str] = Field([], description="List of tags associated with the product")


class UserRegistration(BaseModel):
    """Model untuk registrasi user."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Username must be between 3 and 30 ",
    )
    email: str = Field(..., description="Email must be between 8 and 100 characters")
    password: str = Field(..., min_length=8, description="User password")
    age: Optional[int] = Field(None, ge=18, le=120, description="User age must be greater than or equal to 18")
    is_subscribed: bool = Field(False, description="Subscription status")


class ProductResponse(BaseModel):
    """Model untuk response produk ke user."""

    id: int
    name: str
    description: Optional[str] = None
    price: float
    tax: Optional[float] = None
    is_available: bool = True
    tags: list[str] = []

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class UserPublicResponse(BaseModel):
    """Model untuk response user (tanpa password)."""

    id: int
    username: str
    email: str

    class Config:
        """Pydantic configuration."""

        from_attributes = True


app = FastAPI(
    title="Pydantic Implementation",
    description="A simple API using Pydantic for data validation and serialization",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.post("/products/", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
async def create_product(product_input: ProductInput):
    """Create a new product.

    Args:
        product_input (ProductInput): The product input data.

    Returns:
        ProductResponse: The created product.

    """
    global next_product_id

    # Convert Pydantic model to dict
    new_product_data = product_input.model_dump()
    new_product_data["id"] = next_product_id

    # Insert data to database
    in_memory_products_db[next_product_id] = new_product_data

    # Increment ID untuk produk berikutnya
    next_product_id += 1

    return ProductResponse(**new_product_data)


@app.get("/products/", response_model=list[ProductResponse])
async def get_all_products(
    skip: int = Query(0, ge=0, description="Number of products to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of products to return"),
):
    """Get all products with pagination.

    Args:
        skip (int): Number of products to skip.
        limit (int): Number of products to return.

    Returns:
        list[ProductResponse]: List of products.

    """
    products = list(in_memory_products_db.values())
    return products[skip : skip + limit]


@app.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(product_id: Annotated[int, Path(ge=1, description="Product ID")]):
    """Get a single product by ID.

    Args:
        product_id (int): The ID of the product.

    Returns:
        ProductResponse: The product data.

    Raises:
        HTTPException: If product not found.

    """
    if product_id not in in_memory_products_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    return ProductResponse(**in_memory_products_db[product_id])


@app.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: Annotated[int, Path(ge=1, description="Product ID to update")],
    product_input: ProductInput,
):
    """Update an existing product.

    Args:
        product_id (int): The ID of the product to update.
        product_input (ProductInput): The updated product data.

    Returns:
        ProductResponse: The updated product.

    Raises:
        HTTPException: If product not found.

    """
    if product_id not in in_memory_products_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    # Update product data
    updated_product_data = product_input.model_dump()
    updated_product_data["id"] = product_id

    # Save to database
    in_memory_products_db[product_id] = updated_product_data

    return ProductResponse(**updated_product_data)


@app.delete("/products/{product_id}")
async def delete_product(
    product_id: Annotated[int, Path(ge=1, description="Product ID to delete")],
):
    """Delete a product.

    Args:
        product_id (int): The ID of the product to delete.

    Returns:
        dict: Success message with deleted product data.

    Raises:
        HTTPException: If product not found.

    """
    if product_id not in in_memory_products_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    deleted_product = in_memory_products_db.pop(product_id)

    return {
        "message": "Product deleted successfully",
        "deleted_product": ProductResponse(**deleted_product),
    }


@app.post("/users/", status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserRegistration):
    """Register a new user.

    Args:
        user_data (UserRegistration): User registration data.

    Returns:
        UserPublicResponse: The created user (without password).

    """
    global next_user_id

    # Check if email already exists
    for user in in_memory_users_db.values():
        if user.get("email") == user_data.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

    # Create new user
    new_user = {
        "id": next_user_id,
        "username": user_data.username,
        "email": user_data.email,
        # In production, NEVER store plain password!
        # Use hashing like bcrypt
        "password_hash": user_data.password,  # Should be hashed
        "age": user_data.age,
        "is_subscribed": user_data.is_subscribed,
    }

    in_memory_users_db[next_user_id] = new_user
    next_user_id += 1

    return UserPublicResponse(
        id=new_user["id"],
        username=new_user["username"],
        email=new_user["email"],
    )


@app.get("/users/", response_model=list[UserPublicResponse])
async def get_all_users():
    """Get all users.

    Returns:
        list[UserPublicResponse]: List of all users.

    """
    return [
        UserPublicResponse(
            id=user["id"],
            username=user.get("username", user.get("name", "Unknown")),
            email=user["email"],
        )
        for user in in_memory_users_db.values()
    ]
