function updateCartCount() {
    const cartCountElement = document.getElementById('cart-count');
    if (cartCountElement) {
        let cart = JSON.parse(localStorage.getItem('valentineCart')) || [];
        let totalItems = cart.reduce((sum, item) => sum + item.qty, 0);
        cartCountElement.textContent = totalItems;
    }
}

function addToCartLocal(productId, productName, price, img) {
    let cart = JSON.parse(localStorage.getItem('valentineCart')) || [];
    
    let existingItem = cart.find(item => item.id === productId);
    if (existingItem) {
        existingItem.qty += 1;
    } else {
        cart.push({
            id: productId,
            name: productName,
            price: price,
            img: img,
            qty: 1
        });
    }
    
    localStorage.setItem('valentineCart', JSON.stringify(cart));
    updateCartCount();
    
    alert('Item ditambahkan ke keranjang! ❤️');
}

document.addEventListener('DOMContentLoaded', function() {
    const addButtons = document.querySelectorAll('.btn-add');
    addButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const href = this.getAttribute('href');
            
            const card = this.closest('.product-card');
            const productId = parseInt(href.split('/').pop());
            const productName = card.querySelector('h3').textContent;
            const priceText = card.querySelector('.price').textContent.replace(/[^0-9]/g, '');
            const price = parseInt(priceText);
            const img = card.querySelector('img').src;
            
            addToCartLocal(productId, productName, price, img);
            
            setTimeout(() => {
                window.location.href = href;
            }, 300);
        });
    });
});

// Like button animation
document.addEventListener('DOMContentLoaded', function() {
    const likeBtns = document.querySelectorAll('.like-btn');
    likeBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            // Add animation effect
            this.style.transform = 'scale(1.2)';
            setTimeout(() => {
                this.style.transform = 'scale(1)';
            }, 200);
        });
    });
});