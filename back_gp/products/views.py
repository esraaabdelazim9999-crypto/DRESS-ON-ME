from rest_framework import viewsets
from .models import Category, Product
from django.db.models import Sum, Count
from .serializers import CategorySerializer, ProductSerializer
from django.core.files.storage import default_storage

class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and managing product categories.
    
    Method: GET (List all categories)
    Returns: Hierarchical list of categories with 'children' field.
    """
    queryset = Category.objects.filter(parent__isnull=True)

    serializer_class = CategorySerializer
    pagination_class = None

    def get_permissions(self):
        from rest_framework.permissions import AllowAny, IsAdminUser
        if self.action in ['list', 'retrieve']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAdminUser]
        return [permission() for permission in permission_classes]
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Category, Product

class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and managing products.
    
    Methods: GET (List/Retrieve), POST (Create), PUT/PATCH (Update), DELETE (Destroy)
    Headers: Authorization: Bearer <token> (for POST, PUT, PATCH, DELETE)
    
    POST/PUT Body (Multipart):
        name (str), description (str), price (decimal), category (int), gender (str),
        image (file), secondary_image_1..4 (file),
        variants (list of dicts: {"size": str, "color": str, "stock": int})
    """
    # queryset = Product.objects.all().order_by('-created_at') # Superseded by get_queryset
    serializer_class = ProductSerializer

    filterset_fields = ['category__parent', 'category__slug', 'gender', 'price', 'seller']

    def get_queryset(self):
        user = self.request.user
        queryset = Product.objects.all().order_by('-created_at')

        # Filter by category and all its subcategories recursively
        category_id = self.request.query_params.get('category')
        if category_id:
            try:
                descendant_ids = {int(category_id)}
                to_visit = [int(category_id)]
                while to_visit:
                    curr = to_visit.pop(0)
                    children = Category.objects.filter(parent_id=curr).values_list('id', flat=True)
                    for cid in children:
                        if cid not in descendant_ids:
                            descendant_ids.add(cid)
                            to_visit.append(cid)
                queryset = queryset.filter(category_id__in=descendant_ids)
            except ValueError:
                pass

        # Handle smart colloquial search
        search_query = self.request.query_params.get('search', '').strip()
        if search_query:
            from django.db.models import Q
            try:
                from chatbot.product_search import AR_TO_EN_COLORS
            except ImportError:
                AR_TO_EN_COLORS = {
                    'حمرا': 'red', 'حمرة': 'red', 'حمره': 'red', 'احمر': 'red', 'أحمر': 'red',
                    'زرقا': 'blue', 'ازرق': 'blue', 'أزرق': 'blue',
                    'خضرا': 'green', 'اخضر': 'green', 'أخضر': 'green',
                    'صفرا': 'yellow', 'اصفر': 'yellow', 'أصفر': 'yellow',
                    'سودا': 'black', 'سوده': 'black', 'اسود': 'black', 'أسود': 'black',
                    'بيضا': 'white', 'بيضه': 'white', 'ابيض': 'white', 'أبيض': 'white',
                    'بمبى': 'pink', 'بمبي': 'pink', 'بينك': 'pink', 'وردي': 'pink',
                    'بنفسجي': 'purple', 'موف': 'purple',
                    'بني': 'brown',
                    'رمادي': 'gray', 'رصاصي': 'gray', 'رصاصى': 'gray',
                    'برتقالي': 'orange', 'اورانج': 'orange', 'أورانج': 'orange'
                }
            
            def get_synonyms(word):
                syns = {word}
                en_word = AR_TO_EN_COLORS.get(word, word)
                syns.add(en_word)
                for ar, en in AR_TO_EN_COLORS.items():
                    if en == en_word:
                        syns.add(ar)
                        
                tops_syns = ['top', 'blouse', 'shirt', 't-shirt', 'blouses&shirts', 'tops', 'crop', 'knitwear', 'polo', 'polos', 'بلوزة', 'بلوزه', 'قميص', 'تيشيرت', 'توب', 'بلوزات', 'تيشرت', 'بولو', 'كروب', 'تريكو', 'قمصان']
                if word in tops_syns:
                    syns.update(tops_syns)
                    
                bottoms_syns = ['pants', 'jeans', 'bottoms', 'trousers', 'skirt', 'shorts', 'joggers', 'بنطلون', 'جيب', 'جيبة', 'شورت', 'بناطيل', 'جيبات', 'جينز', 'شورتات', 'بنطال']
                if word in bottoms_syns:
                    syns.update(bottoms_syns)
                    
                dresses_syns = ['dress', 'dresses', 'gown', 'maxi', 'mini', 'evening', 'فستان', 'دريس', 'فساتين', 'سواريه', 'ماكسي', 'ميني']
                if word in dresses_syns:
                    syns.update(dresses_syns)
                    
                shoes_syns = ['shoe', 'shoes', 'heels', 'sneakers', 'boots', 'sandals', 'footwear', 'flats', 'slippers', 'شوز', 'شوزات', 'حذاء', 'جزمة', 'جزمه', 'جزم', 'كوتشي', 'كوتشيات', 'هيلز', 'هيلزات', 'صندل', 'صنادل', 'بوت', 'احذية', 'أحذية', 'كعب', 'شبشب', 'شباشب', 'سليبر', 'فلات', 'فلاتس']
                if word in shoes_syns:
                    syns.update(shoes_syns)
                    
                bags_syns = ['bag', 'bags', 'backpack', 'purse', 'handbag', 'شنطة', 'شنط', 'حقيبة', 'حقائب', 'شنطه', 'باكباك', 'بورتفيه']
                if word in bags_syns:
                    syns.update(bags_syns)
                    
                accessories_syns = ['accessory', 'accessories', 'jewelry', 'necklace', 'ring', 'bracelet', 'earring', 'watch', 'belt', 'sunglasses', 'scarf', 'hat', 'اكسسوار', 'اكسسوارات', 'مجوهرات', 'ساعة', 'خاتم', 'سلسلة', 'حلق', 'عقد', 'ساعه', 'حزام', 'نظارة', 'نضارة', 'طاقية', 'كاب', 'سكارف', 'طرحة', 'حجاب', 'خواتم', 'سلاسل']
                if word in accessories_syns:
                    syns.update(accessories_syns)
                    
                outerwear_syns = ['jacket', 'coat', 'outerwear', 'hoodie', 'sweater', 'blazer', 'جاكيت', 'بالطو', 'معطف', 'هودي', 'سويتر', 'بليزر', 'جواكت']
                if word in outerwear_syns:
                    syns.update(outerwear_syns)
                    
                beauty_syns = ['beauty', 'makeup', 'cosmetics', 'lipstick', 'foundation', 'skincare', 'blush', 'shadow', 'lens', 'perfume', 'fragrance', 'مكياج', 'ميكاب', 'ميكب', 'روج', 'فاونديشن', 'تجميل', 'عناية', 'سكين كير', 'بلاشر', 'ايشادو', 'عدسات', 'لينسز', 'عطر', 'برفان', 'عطور']
                if word in beauty_syns:
                    syns.update(beauty_syns)
                    
                sleepwear_syns = ['sleepwear', 'pajamas', 'onesies', 'baby', 'kids', 'بيجامة', 'بيجامات', 'لانجري', 'أطفال', 'اطفال', 'بيبي']
                if word in sleepwear_syns:
                    syns.update(sleepwear_syns)
                    
                return syns

            words = search_query.lower().split()
            search_filters = Q()
            for word in words:
                word_syns = get_synonyms(word)
                word_q = Q()
                for syn in word_syns:
                    word_q |= (
                        Q(name__icontains=syn) |
                        Q(description__icontains=syn) |
                        Q(category__name__icontains=syn) |
                        Q(available_colors__icontains=syn) |
                        Q(fabric_type__icontains=syn) |
                        Q(seller__profile__brand_name__icontains=syn) |
                        Q(seller__username__icontains=syn)
                    )
                search_filters &= word_q
            
            queryset = queryset.filter(search_filters)

        # Frontend doesn't send stock or variants currently, so filtering by stock=0 hides all new products.
        # Instead, we filter by is_available=True.
        from django.db.models import Q
        if user.is_authenticated:
            # Show if available OR if I am the seller
            queryset = queryset.filter(Q(is_available=True) | Q(seller=user))
        else:
            # Guest: strictly available
            queryset = queryset.filter(is_available=True)
            
        # Handle sale filter
        is_sale = self.request.query_params.get('is_sale')
        if is_sale and str(is_sale).lower() in ['true', '1']:
            from django.db.models import F
            queryset = queryset.filter(price__lt=F('price_before_sale'), price_before_sale__gt=0)
            
        return queryset.distinct()

    ordering_fields = ['price', 'created_at']

    def perform_create(self, serializer):
        user = self.request.user
        # Frontend doesn't send stock or availability, so we default to 100 stock and available=True
        stock = self.request.data.get('stock', 100)
        
        is_available_raw = self.request.data.get('is_available', True)
        is_available = False if str(is_available_raw).lower() in ['false', '0'] else True
        
        product = serializer.save(seller=user, stock=stock, is_available=is_available)

        # Handle secondary images
        additional_images = []
        for i in range(1, 5):
            image_key = f'secondary_image_{i}'
            if image_key in self.request.FILES:
                file_obj = self.request.FILES[image_key]
                file_name = default_storage.save(f'products/secondary/{file_obj.name}', file_obj)
                file_url = default_storage.url(file_name)
                additional_images.append({'image': file_url})
        
        if additional_images:
            product.additional_images = additional_images
        
        fabric_focus = []
        for i in range(0, 10):
            image_key = f'fabric_focus_{i}'
            if image_key in self.request.FILES:
                file_obj = self.request.FILES[image_key]
                file_name = default_storage.save(f'products/fabric_focus/{file_obj.name}', file_obj)
                file_url = default_storage.url(file_name)
                fabric_focus.append(file_url)
                
        if fabric_focus:
            product.fabric_focus = fabric_focus
            
        if additional_images or fabric_focus:
            update_fields = []
            if additional_images: update_fields.append('additional_images')
            if fabric_focus: update_fields.append('fabric_focus')
            product.save(update_fields=update_fields)
    
    def perform_update(self, serializer):
        """Only allow seller to update their own products"""
        product = self.get_object()
        if product.seller != self.request.user:
            raise PermissionDenied("You can only update your own products.")
        product = serializer.save()

        # Handle secondary images update if any new ones are uploaded
        has_new_secondary = any(f'secondary_image_{i}' in self.request.FILES for i in range(1, 5))
        
        if has_new_secondary:
            additional_images = []
            for i in range(1, 5):
                image_key = f'secondary_image_{i}'
                if image_key in self.request.FILES:
                    file_obj = self.request.FILES[image_key]
                    file_name = default_storage.save(f'products/secondary/{file_obj.name}', file_obj)
                    file_url = default_storage.url(file_name)
                    additional_images.append({'image': file_url})
            
            product.additional_images = additional_images
            
        has_new_fabric = any(f'fabric_focus_{i}' in self.request.FILES for i in range(0, 10))
        if has_new_fabric:
            fabric_focus = []
            for i in range(0, 10):
                image_key = f'fabric_focus_{i}'
                if image_key in self.request.FILES:
                    file_obj = self.request.FILES[image_key]
                    file_name = default_storage.save(f'products/fabric_focus/{file_obj.name}', file_obj)
                    file_url = default_storage.url(file_name)
                    fabric_focus.append(file_url)
            product.fabric_focus = fabric_focus
            
        if has_new_secondary or has_new_fabric:
            update_fields = []
            if has_new_secondary: update_fields.append('additional_images')
            if has_new_fabric: update_fields.append('fabric_focus')
            product.save(update_fields=update_fields)
    
    def perform_destroy(self, instance):
        """Only allow seller to delete their own products"""
        if instance.seller != self.request.user:
            raise PermissionDenied("You can only delete your own products.")
        instance.delete()

    @action(detail=True, methods=['get', 'post'], url_path='reviews')
    def reviews(self, request, pk=None):
        """
        List or create reviews for a specific product.
        
        Headers: Authorization: Bearer <token> (Required for POST)
        Methods: GET, POST
        POST Body:
            rating (int), comment (str)
        """
        product = self.get_object()

        if request.method == 'GET':
            reviews = product.reviews.all().order_by('-created_at')
            from .serializers import ReviewSerializer # Local import to avoid circular dependency if any
            serializer = ReviewSerializer(reviews, many=True, context={'request': request})
            return Response(serializer.data)
        
        elif request.method == 'POST':
            if not request.user.is_authenticated:
                return Response({'detail': 'Authentication required'}, status=401)
            
            from .models import Review
            
            rating = request.data.get('rating')
            comment = request.data.get('comment', '')
            parent_id = request.data.get('parent')
            
            if parent_id:
                # It's a reply, allow multiple
                from .serializers import ReviewSerializer
                data = request.data.copy()
                data['product'] = product.id
                serializer = ReviewSerializer(data=data, context={'request': request})
                if serializer.is_valid():
                    serializer.save(user=request.user, product=product)
                    return Response(serializer.data, status=201)
                return Response(serializer.errors, status=400)
            else:
                review = Review.objects.filter(product=product, user=request.user, parent__isnull=True).first()
                
                if rating is not None and int(rating) == 0:
                    if review:
                        review.delete()
                    return Response({'detail': 'Review deleted or not created'}, status=200)
                
                if review:
                    # Update existing top-level review
                    if rating is not None:
                        review.rating = int(rating)
                    if comment is not None:
                        review.comment = comment
                    if 'image' in request.FILES:
                        review.image = request.FILES['image']
                    review.save()
                    from .serializers import ReviewSerializer
                    serializer = ReviewSerializer(review, context={'request': request})
                    return Response(serializer.data, status=200)
                else:
                    from .serializers import ReviewSerializer
                    data = request.data.copy()
                    data['product'] = product.id
                    serializer = ReviewSerializer(data=data, context={'request': request})
                    if serializer.is_valid():
                        serializer.save(user=request.user, product=product)
                        return Response(serializer.data, status=201)
                    return Response(serializer.errors, status=400)


    @action(detail=True, methods=['post'], url_path='dislike')
    def dislike(self, request, pk=None):
        from rest_framework import permissions
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=401)
        product = self.get_object()
        from .models import Review
        review, created = Review.objects.get_or_create(user=request.user, product=product)
        if review.is_dislike:
            review.is_dislike = False
            review.save()
            return Response({'status': 'undisliked', 'count': Review.objects.filter(product=product, is_dislike=True).count()})
        else:
            review.is_dislike = True
            review.is_like = False # mutually exclusive
            review.save()
            
            # If disliked, remove from wishlist (like) to keep backward compatibility
            from orders.models import Wishlist
            wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
            wishlist.products.remove(product)
            
            return Response({'status': 'disliked', 'count': Review.objects.filter(product=product, is_dislike=True).count()})

    @action(detail=True, methods=['post'], url_path='like')
    def like(self, request, pk=None):
        from rest_framework import permissions
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=401)
        product = self.get_object()
        from .models import Review
        review, created = Review.objects.get_or_create(user=request.user, product=product)
        if review.is_like:
            review.is_like = False
            review.save()
            return Response({'status': 'unliked', 'count': Review.objects.filter(product=product, is_like=True).count()})
        else:
            review.is_like = True
            review.is_dislike = False # mutually exclusive
            review.save()
            return Response({'status': 'liked', 'count': Review.objects.filter(product=product, is_like=True).count()})

