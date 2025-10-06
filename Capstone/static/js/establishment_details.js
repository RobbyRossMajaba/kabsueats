// =======================================================
// CORE CART LOGIC (Mula sa kabsueats.js - Idinagdag para gumana)
// =======================================================

// Tiyakin na ang updateCartBadge ay defined globally
window.updateCartBadge = function(count) {
    const badge = document.getElementById('cart-count-badge');
    if (badge) {
        if (count > 0) {
            badge.textContent = count;
            badge.style.display = 'block';
        } else {
            badge.style.display = 'none';
        }
    }
};

/**
 * Nag-ha-handle ng pag-clear ng cart at pagkatapos ay muling mag-a-add ng item.
 * Tinatawag kapag may 409 conflict (magkaibang establishment).
 * @param {string} itemId - ID ng Menu Item.
 * @param {string} csrfToken - CSRF Token.
 * @param {HTMLElement} button - Ang button na pinindot.
 * @param {number} quantity - Dami ng item.
 * @returns {Promise<void>}
 */
window.clearCartAndReadd = function(itemId, csrfToken, button, quantity) {
    const action = button.dataset.action || 'add';
    
    // 1. I-clear ang Cart (kailangan ng CLEAR_CART_URL at getCookie na galing sa template/DOM)
    return fetch(CLEAR_CART_URL, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert("Old cart cleared. Now attempting to add the new item...");
            // 2. I-add muli ang Item (recursive call sa addToCart)
            return window.addToCart(itemId, quantity, csrfToken, button, 'Item', action);
        } else {
            throw new Error(data.message || 'Failed to clear cart.');
        }
    });
};


/**
 * Core logic para mag-dagdag ng item sa cart.
 * @param {string} itemId - ID ng Menu Item.
 * @param {number} quantity - Dami ng item.
 * @param {string} csrfToken - CSRF Token.
 * @param {HTMLElement} buttonElement - Ang button na pinindot (para sa UI update).
 * @param {string} itemName - Pangalan ng item (para sa alerts).
 * @param {string} action - 'add' o 'buy-now'.
 * @returns {Promise<void>}
 */
window.addToCart = function(itemId, quantity, csrfToken, buttonElement, itemName, action) {
    return new Promise((resolve, reject) => {
        
        // Tiyakin na defined ang global URLs (dapat galing sa Django template)
        if (typeof ADD_TO_CART_URL === 'undefined' || typeof VIEW_CART_URL === 'undefined' || typeof CLEAR_CART_URL === 'undefined') {
            alert("Configuration Error: Missing required URL variables. Please check your Django template.");
            reject(new Error("Missing URL variables."));
            return;
        }

        // 1. UI Feedback
        if (buttonElement) {
             // Store original text bago mag-bago
             buttonElement.dataset.originalText = buttonElement.innerHTML;
             buttonElement.disabled = true;
             buttonElement.innerHTML = `<i class="fas fa-spinner fa-spin"></i> ${action === 'buy-now' ? 'Processing...' : 'Adding...'}`;
        }
        
        // 2. Prepare Data
        const formData = new FormData();
        formData.append('menu_item_id', itemId);
        formData.append('quantity', quantity);
        
        // 3. Fetch Request
        fetch(ADD_TO_CART_URL, {
            method: 'POST',
            body: formData,
            headers: { 'X-CSRFToken': csrfToken }
        })
        .then(response => {
            // HAWAKIN ANG 409 (Different Establishment Error)
            if (response.status === 409) {
                return response.json().then(error => {
                    error.status = 409;
                    throw error;
                });
            } else if (!response.ok) {
                // Hawakan ang iba pang HTTP error
                return response.json().catch(() => {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }).then(error => {
                    throw error;
                });
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                if (typeof window.updateCartBadge === 'function') {
                    window.updateCartBadge(data.cart_count); // Update the visual cart badge
                }
                
                alert(`Successfully added ${quantity}x ${itemName} to cart.`);
                
                // Redirect if the button action was 'buy-now'
                if (action === 'buy-now') {
                    window.location.href = VIEW_CART_URL;
                }
                
                resolve();
            } else {
                // Failure due to server-side validation/logic error
                throw new Error(data.message || 'Error adding item: Unknown issue.');
            }
        })
        .catch(error => {
            console.error('Add to Cart Error:', error);
            
            // 4. Handle 409 Conflict (Clear & Re-add)
            if (error.status === 409) {
                const confirmClear = confirm(error.message + "\nDo you want to clear your current cart and add this item instead?");
                
                if (confirmClear) {
                    // Mag-clear at Mag-readd. I-return ang promise para ma-defer ang .finally()
                    return window.clearCartAndReadd(itemId, csrfToken, buttonElement, quantity)
                        .then(() => {
                            // Success re-add, redirect if 'buy-now'
                            if (action === 'buy-now') {
                                window.location.href = VIEW_CART_URL;
                            }
                            resolve(); // Resolve the main promise
                        })
                        .catch(readdError => {
                             // Error during clear/readd
                            alert('Error during clear and re-add process: ' + readdError.message);
                            reject(readdError);
                        });
                } else {
                    // User cancelled clear/re-add
                    reject(new Error("Cart operation cancelled by user.")); 
                }
            } else {
                // Iba pang error
                 alert(`An error occurred: ${error.message}`);
                 reject(error);
            }
        })
        .finally(() => {
            // 5. Restore Button State (Kung hindi nag-redirect)
            if (buttonElement && !window.location.href.includes(VIEW_CART_URL)) {
                // Restore only if the button is still disabled and hasn't been re-added successfully
                if (buttonElement.disabled) {
                    buttonElement.disabled = false;
                    buttonElement.innerHTML = buttonElement.dataset.originalText || '<i class="fas fa-cart-plus"></i> Add to Cart';
                }
            }
        });
    });
};

// Ginagawa itong global para ma-access ng mga button sa HTML (e.g., onclick="handleModalAddToCart(this)")
function getCookie(name) {
// Kinakailangan ng getCookie para gumana ang getCsrfToken sa mga browser na walang
// document.querySelector('[name=csrfmiddlewaretoken]').
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            let cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}


// =======================================================
// ESTABLISHMENT_DETAILS.JS (Ang iyong orihinal na code na kinumpleto)
// =======================================================
document.addEventListener('DOMContentLoaded', function () {
    // Tiyakin na ang mga global variable na galing sa Django template ay available:
    // ESTABLISHMENT_ID, IS_USER_AUTHENTICATED, BASE_URL_ROOT, VIEW_CART_URL, ADD_TO_CART_URL, CLEAR_CART_URL
    
    // =======================================================
    // I. DOM ELEMENTS
    // =======================================================

    // DOM Elements para sa Reviews
    const reviewModal = document.getElementById('reviewModal');
    const addReviewBtn = document.getElementById('addReviewBtn');
    const modalStars = document.getElementById('modalStars');
    const ratingInput = document.getElementById('ratingInput');
    const reviewForm = document.getElementById('reviewForm');
    const commentInput = document.getElementById('comment');
    const allReviewsList = document.getElementById('allReviewsList');
    const modalTitle = document.getElementById('modalTitle');
    const filterButtons = document.querySelectorAll('.btn-review-filter');
    const noFilteredReviewsMessage = document.getElementById('noFilteredReviews');
    const noReviewsMessage = document.getElementById('noReviewsMessage'); 
    const allReviews = Array.from(allReviewsList.querySelectorAll('.review-item'));

    // DOM Elements para sa Item Detail Modal
    const itemDetailModal = document.getElementById('itemDetailModal');
    const modalItemId = document.getElementById('modalItemId');
    const modalAddToCartBtn = document.getElementById('modalAddToCartBtn');
    const modalItemTitle = document.getElementById('itemDetailModalTitle');
    const modalItemImage = document.getElementById('modalItemImage');
    const modalItemPrice = document.getElementById('modalItemPrice');
    const modalItemDescription = document.getElementById('modalItemDescription');
    const itemQuantityInput = document.getElementById('itemQuantity'); 
    
    const buyNowBtn = itemDetailModal ? itemDetailModal.querySelector('.buy-now-btn') : null;


    // =======================================================
    // II. HELPER FUNCTIONS
    // =======================================================
    function getCsrfToken() {
        // Tiyakin na ang CSRF token ay nakuha mula sa DOM
        const tokenElement = document.querySelector('[name=csrfmiddlewaretoken]');
        return tokenElement ? tokenElement.value : '';
    }

    /** Nag-i-update ng star icons batay sa rating. */
    function updateStarRating(rating) {
        ratingInput.value = rating;
        Array.from(modalStars.children).forEach(star => {
            if (parseInt(star.dataset.rating) <= rating) {
                star.classList.remove('far');
                star.classList.add('fas', 'filled');
                star.setAttribute('aria-checked', 'true');
            } else {
                star.classList.remove('fas', 'filled');
                star.classList.add('far');
                star.setAttribute('aria-checked', 'false');
            }
        });
    }

    // =======================================================
    // III. REVIEW LOGIC
    // =======================================================
    
    /**
     * Ina-apply ang filter sa mga reviews.
     * @param {string} filterType - 'all', 'good', o 'bad'.
     */
    function applyReviewFilter(filterType) {
        let visibleCount = 0;
        
        if (noReviewsMessage) noReviewsMessage.style.display = 'none';

        allReviews.forEach(review => {
            const rating = parseInt(review.dataset.rating);
            let show = false;

            if (filterType === 'all') {
                show = true;
            } else if (filterType === 'good' && rating >= 4) {
                show = true;
            } else if (filterType === 'bad' && rating <= 3) {
                show = true;
            }

            if (show) {
                review.style.display = 'flex';
                visibleCount++;
            } else {
                review.style.display = 'none';
            }
        });

        if (visibleCount === 0) {
            noFilteredReviewsMessage.style.display = 'block';
        } else {
            noFilteredReviewsMessage.style.display = 'none';
        }
    }

    // Review Filter Event Listeners
    filterButtons.forEach(button => {
        button.addEventListener('click', function () {
            filterButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            applyReviewFilter(this.dataset.filter);
        });
    });

    /** Nag-o-open ng Review Modal para sa New o Edit. */
    window.openReviewModal = function (isEdit = false, reviewData = {}) {
        if (!IS_USER_AUTHENTICATED) {
            alert("Please log in to write a review.");
            window.location.href = '/accounts/login/'; 
            return;
        }

        if (isEdit) {
            modalTitle.textContent = 'Edit Your Review';
            reviewForm.action = BASE_URL_ROOT + 'edit_review/' + reviewData.id + '/';
            commentInput.value = reviewData.comment;
            updateStarRating(reviewData.rating);
        } else {
            modalTitle.textContent = 'Write a Review';
            reviewForm.action = BASE_URL_ROOT + 'submit_review/';
            commentInput.value = '';
            updateStarRating(0);
        }
        reviewModal.style.display = 'block';
    }

    /** Nag-ko-close ng Review Modal. */
    window.closeReviewModal = function () {
        reviewModal.style.display = 'none';
        updateStarRating(0);
        reviewForm.reset();
    }
    
    // Star Rating Event Handlers
    modalStars.addEventListener('mouseover', function(e) {
        if (e.target.tagName === 'I' && e.target.closest('#modalStars')) {
            const hoverRating = parseInt(e.target.dataset.rating);
            updateStarRating(hoverRating);
        }
    });

    modalStars.addEventListener('click', function(e) {
        if (e.target.tagName === 'I' && e.target.closest('#modalStars')) {
            const newRating = parseInt(e.target.dataset.rating);
            ratingInput.value = newRating; // Permanent set on click
            updateStarRating(newRating);
        }
    });

    modalStars.addEventListener('mouseout', function() {
        updateStarRating(parseInt(ratingInput.value));
    });

    if (addReviewBtn) {
        addReviewBtn.addEventListener('click', () => openReviewModal(false));
    }

    // Edit Review Handler
    document.body.addEventListener('click', function(e) {
        if (e.target.classList.contains('edit-review')) {
            const btn = e.target;
            const reviewData = {
                id: btn.dataset.reviewId,
                rating: parseInt(btn.dataset.rating),
                comment: btn.dataset.comment
            };
            openReviewModal(true, reviewData);
        }
    });
    
    // Delete Review Handler 
    document.body.addEventListener('click', function(e) {
        if (e.target.classList.contains('delete-review')) {
            const reviewId = e.target.dataset.reviewId;
            if (confirm('Are you sure you want to delete your review? This action cannot be undone.')) {
                const deleteForm = document.getElementById('delete-review-form');
                deleteForm.action = BASE_URL_ROOT + 'delete_review/' + reviewId + '/';
                deleteForm.submit();
            }
        }
    });


    // =======================================================
    // IV. MENU FILTERING LOGIC
    // =======================================================

    const menuList = document.getElementById('menuList');
    const allMenuItems = Array.from(document.querySelectorAll('.menu-item'));
    
    window.filterMenuItems = function() {
        const searchText = document.getElementById('menuSearchInput').value.toLowerCase();
        const priceFilter = document.getElementById('priceFilter').value;
        const isBestSellerFilterActive = document.getElementById('bestSellerFilter').classList.contains('active');
        const itemsToShow = [];

        // 1. Filtering Logic
        allMenuItems.forEach(item => {
            const itemName = item.querySelector('.menu-name').textContent.toLowerCase();
            const itemDescription = item.querySelector('.menu-description').textContent.toLowerCase();
            const isTopSeller = item.dataset.isTopSeller === 'true';

            const matchesSearch = itemName.includes(searchText) || itemDescription.includes(searchText);
            const matchesBestSeller = !isBestSellerFilterActive || isTopSeller;

            if (matchesSearch && matchesBestSeller) {
                itemsToShow.push(item);
            }
        });

        // 2. Sorting Logic
        if (priceFilter === 'highest') {
            itemsToShow.sort((a, b) => parseFloat(b.dataset.price) - parseFloat(a.dataset.price));
        } else if (priceFilter === 'lowest') {
            itemsToShow.sort((a, b) => parseFloat(a.dataset.price) - parseFloat(b.dataset.price));
        }

        // 3. Display Logic
        menuList.innerHTML = '';
        if (itemsToShow.length > 0) {
            itemsToShow.forEach(item => menuList.appendChild(item));
            document.getElementById('noMenuItemsFound').style.display = 'none';
        } else {
            document.getElementById('noMenuItemsFound').style.display = 'block';
        }
    }

    window.toggleBestSellerFilter = function() {
        const button = document.getElementById('bestSellerFilter');
        button.classList.toggle('active');
        button.setAttribute('aria-pressed', button.classList.contains('active'));
        filterMenuItems();
    }
    
    // =======================================================
    // V. ITEM DETAIL MODAL LOGIC (Display and Quantity)
    // =======================================================

    /** Nagbubukas ng Item Detail Modal. */
    window.openItemDetailModal = function(menuItemElement) {
        const itemId = menuItemElement.dataset.itemId;
        const itemName = menuItemElement.dataset.itemName;
        const itemPrice = menuItemElement.dataset.price;
        const itemDescription = menuItemElement.dataset.itemDescription;
        const itemImageUrl = menuItemElement.dataset.itemImageUrl;

        modalItemId.value = itemId;
        modalItemTitle.textContent = itemName;
        modalItemImage.src = itemImageUrl;
        modalItemPrice.textContent = '₱ ' + parseFloat(itemPrice).toFixed(2);
        modalItemDescription.textContent = itemDescription;
        itemQuantityInput.value = 1; // I-reset ang quantity
        
        itemDetailModal.style.display = 'block';
    }

    /** Nag-ko-close ng Item Detail Modal. */
    window.closeItemDetailModal = function() {
        itemDetailModal.style.display = 'none';
    }

    /** Nag-u-update ng quantity sa modal. */
    window.updateModalQuantity = function(change) {
        let currentQuantity = parseInt(itemQuantityInput.value);
        let newQuantity = currentQuantity + change;
        
        if (newQuantity < 1) {
            newQuantity = 1;
        }
        itemQuantityInput.value = newQuantity;
    }


    // =======================================================
    // VI. FINAL SETUP
    // =======================================================
    
    // Close modal on outside click (Generic for both modals)
    window.onclick = function(event) {
        if (event.target == reviewModal) {
            closeReviewModal();
        }
        if (event.target == itemDetailModal) {
            closeItemDetailModal();
        }
    }
    
    // I-set ang Buy Now button na gamitin ang handleModalAddToCart
    if (buyNowBtn) {
        // Tiyakin na ang Buy Now button ay gumagamit ng 'buy-now' action
        buyNowBtn.onclick = function() {
             window.handleModalAddToCart(buyNowBtn);
        };
    }

    // Final review filter at page load
    applyReviewFilter('all');
});

// =======================================================
// VII. CART/CHECKOUT DELEGATION LOGIC
// =======================================================

function handleQuickAddToCart(buttonElement, event) {
    if (event) {
        event.stopPropagation(); // Pigilan ang pag-trigger ng modal
    }
    
    // Check for IS_USER_AUTHENTICATED is handled inside addToCart via alert/redirect
    
    const cardElement = buttonElement.closest('.menu-item-card');
    const itemId = cardElement ? cardElement.dataset.itemId : null;
    const itemName = cardElement ? cardElement.dataset.itemName : 'Item';

    if (!itemId) {
        alert("Error: Item ID not found for quick add.");
        return;
    }
    
    const quantity = 1; // Default Quantity for Quick Add
    const csrfToken = window.getCookie('csrftoken'); // Gumamit ng global getCookie
    
    if (!csrfToken) {
        alert("Security Error: CSRF token not found. Please reload.");
        return;
    }

    // I-call ang core logic
    window.addToCart(itemId, quantity, csrfToken, buttonElement, itemName, "add");
}
window.handleQuickAddToCart = handleQuickAddToCart;


// Ginagawa itong global para sa modal button
function handleModalAddToCart(buttonElement) {
    // Check for IS_USER_AUTHENTICATED is handled inside addToCart via alert/redirect
    
    const itemDetailModal = document.getElementById('itemDetailModal');
    const modalItemId = itemDetailModal.querySelector('#modalItemId');
    const quantityInput = itemDetailModal.querySelector('#itemQuantity');
    // Ginamit ang modalItemTitle imbes na modalItemName
    const itemNameDisplay = itemDetailModal.querySelector('#itemDetailModalTitle'); 
    
    const itemId = modalItemId ? modalItemId.value : null;
    const quantity = quantityInput ? parseInt(quantityInput.value) : 1;
    const itemName = itemNameDisplay ? itemNameDisplay.textContent : 'Item';
    const action = buttonElement.dataset.action || 'add'; // 'add' or 'buy-now'
    
    if (!itemId || isNaN(quantity) || quantity < 1) {
        alert("Error: Invalid item selection or quantity.");
        return;
    }
    
    const csrfToken = window.getCookie('csrftoken'); 
    
    if (!csrfToken) {
        alert("Security Error: CSRF token not found. Please reload.");
        return;
    }

    // I-call ang core logic
    window.addToCart(itemId, quantity, csrfToken, buttonElement, itemName, action)
    .then(() => {
        // Success: Isara ang modal kung 'add' lang ang action
        if (action === 'add') {
             window.closeItemDetailModal(); 
        } 
    })
    .catch(error => {
        // Isara ang modal kung 'add' ang action at hindi kinansela ng user ang clear cart
        const cartOperationCancelled = error.message === "Cart operation cancelled by user.";

        if (action === 'add' && !cartOperationCancelled) {
             window.closeItemDetailModal(); 
        } 
    });
};
window.handleModalAddToCart = handleModalAddToCart;