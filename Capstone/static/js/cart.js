function proceedToCheckout(button) {
    // I-disable ang button para maiwasan ang multiple clicks
    button.disabled = true;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';

    // Gumawa ng POST request sa PayMongo Checkout URL
    fetch(PAYMONGO_CHECKOUT_URL, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken'), // Kailangan mong mag-define ng getCookie function
            'Content-Type': 'application/json'
        },
        // Hindi na kailangan ng body dahil kukunin ng view ang data mula sa user's active cart
    })
    .then(response => response.json())
    .then(data => {
        if (data.checkout_url) {
            // I-redirect ang user sa PayMongo page
            window.location.href = data.checkout_url;
        } else {
            alert('Error creating checkout session: ' + (data.error || 'Unknown error'));
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-money-check-alt"></i> Pay with GCash (via PayMongo)';
        }
    })
    .catch(error => {
        console.error('Fetch error:', error);
        alert('An unexpected error occurred during checkout.');
        button.disabled = false;
        button.innerHTML = '<i class="fas fa-money-check-alt"></i> Pay with GCash (via PayMongo)';
    });
}