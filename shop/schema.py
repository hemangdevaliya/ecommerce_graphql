import graphene
from graphene_django import DjangoObjectType
from .models import Product, Cart, CartItem, Order
import graphql_jwt
from graphene_django.types import DjangoObjectType
from django.contrib.auth.models import User
from graphql_jwt.decorators import login_required


class ProductType(DjangoObjectType):
    class Meta:
        model = Product
        fields = ("id", "name", "price", "stock")


class CartItemType(DjangoObjectType):
    class Meta:
        model = CartItem
        fields = ("product", "quantity")


class OrderType(DjangoObjectType):
    class Meta:
        model = Order
        fields = ("user", "total_amount", "created_at")


class CartType(DjangoObjectType):
    total_price = graphene.Float()

    class Meta:
        model = Cart
        fields = ("items",)

    def resolve_total_price(self, info):
        return sum(
            item.product.price * item.quantity
            for item in self.items.all()
        )

class Query(graphene.ObjectType):
    products = graphene.List(ProductType)
    cart = graphene.Field(CartType)
    orders = graphene.List(OrderType)

    def resolve_products(self, info):
        return Product.objects.all()
    
    @login_required
    def resolve_orders(self, info):
        user = info.context.user
        if user.is_anonymous:
            return Order.objects.none()
        return Order.objects.filter(user=user)

    def resolve_cart(self, info):
        user = info.context.user
        if user.is_anonymous:
            return None
        return Cart.objects.get(user=user)

class AddToCart(graphene.Mutation):
    class Arguments:
        product_id = graphene.Int(required=True)
        quantity = graphene.Int(required=True)

    success = graphene.Boolean()
    @login_required
    def mutate(self, info, product_id, quantity):
        user = info.context.user
        cart, _ = Cart.objects.get_or_create(user=user)
        product = Product.objects.get(id=product_id)

        CartItem.objects.create(
            cart=cart,
            product=product,
            quantity=quantity
        )

        return AddToCart(success=True)

class PlaceOrder(graphene.Mutation):
    order_id = graphene.Int()
    
    @login_required
    def mutate(self, info):
        user = info.context.user
        cart = Cart.objects.get(user=user)

        total = sum(
            item.product.price * item.quantity
            for item in cart.items.all()
        )

        order = Order.objects.create(
            user=user,
            total_amount=total
        )

        cart.items.all().delete()

        return PlaceOrder(order_id=order.id)

# New Add to Product
class CreateProduct(graphene.Mutation):
    class Arguments:
        name = graphene.String(required=True)
        price = graphene.Float(required=True)
        stock = graphene.Int(required=True)

    product = graphene.Field(ProductType)
    
    def mutate(self, info, name, price, stock):
        product = Product.objects.create(
            name=name, price=price, stock=stock
        )
        return CreateProduct(product=product)

class UserType(DjangoObjectType):
    class Meta:
        model = User
        fields = ("id", "username")

class AuthMutation(graphene.ObjectType):
    token_auth = graphql_jwt.ObtainJSONWebToken.Field()
    verify_token = graphql_jwt.Verify.Field()
    refresh_token = graphql_jwt.Refresh.Field()

class Mutation(graphene.ObjectType):
    add_to_cart = AddToCart.Field()
    place_order = PlaceOrder.Field()
    create_product = CreateProduct.Field()
    token_auth = graphql_jwt.ObtainJSONWebToken.Field()
    refresh_token = graphql_jwt.Refresh.Field()
    verify_token = graphql_jwt.Verify.Field()


schema = graphene.Schema(query=Query, mutation=Mutation)
