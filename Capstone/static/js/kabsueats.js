function openPage(evt, pageName) {
    var i, pagecontent, pagelinks;
    pagecontent = document.getElementsByClassName("pagecontent");
    for (i = 0; i < pagecontent.length; i++) {
        pagecontent[i].style.display = "none";
    }
    pagelinks = document.getElementsByClassName("pagelinks");
    for (i = 0; i < pagelinks.length; i++) {
        pagelinks[i].className = pagelinks[i].className.replace(" active", "");
    }
    document.getElementById(pageName).style.display = "block";
    evt.currentTarget.className += " active";
}

document.addEventListener('DOMContentLoaded', function () {
    document.getElementById("defaultOpen").click();
    applyFilters();
    toggleSearchButton();
});

function on() { document.getElementById("overlay").style.display = "block"; }
function off() { document.getElementById("overlay").style.display = "none"; }

function toggleSearchButton() {
    const searchInput = document.getElementById("searchInput");
    const searchButton = document.querySelector(".search_button");
    if (searchInput && searchButton) {
        if (searchInput.value.trim().length > 0) {
            searchButton.disabled = false;
            searchButton.style.opacity = "1";
            searchButton.style.cursor = "pointer";
        } else {
            searchButton.disabled = true;
            searchButton.style.opacity = "0.5";
            searchButton.style.cursor = "not-allowed";
        }
    }
}

document.addEventListener("DOMContentLoaded", function () {
    const homeButton = document.querySelector(".icon_home");
    if (homeButton) {
        homeButton.addEventListener("click", function (event) {
            event.preventDefault();
            window.location.href = "/kabsueats/";
        });
    }
});

// THE FIXED AND IMPROVED applyFilters() FUNCTION
function applyFilters() {
    // Get filter values
    const searchTerm = document.getElementById('searchInput').value.toLowerCase().trim();
    const selectedStatus = document.getElementById('statusFilter').value;
    const selectedAlphabet = document.getElementById('alphabetFilter').value.toLowerCase();
    const selectedDistanceSort = document.getElementById('distanceFilter').value;
    const selectedRatingsSort = document.getElementById('ratingsFilter').value;

    // Get the current URL category from the URL path
    const currentUrl = new URL(window.location.href);
    const urlCategory = currentUrl.pathname.includes('karenderya') ? 'karenderya' : currentUrl.pathname.includes('cafe_establishments') ? 'cafe' : '';

    // Get all establishment items
    const allItems = Array.from(document.querySelectorAll('.food-establishment-item'));
    const container = document.querySelector('.nearest_slidescontainer');
    const noResultsMessage = document.getElementById('noResultsMessage');

    let visibleItems = [];

    // Apply filters to determine which items should be visible
    allItems.forEach(item => {
        const itemName = item.dataset.name;
        const itemStatus = item.dataset.status;
        const itemCategory = item.dataset.category;

        let isVisible = true;

        // Check if the item matches the search term
        if (searchTerm && !itemName.includes(searchTerm)) {
            isVisible = false;
        }

        // Check if the item matches the status filter
        if (selectedStatus && itemStatus !== selectedStatus) {
            isVisible = false;
        }

        // Check if the item matches the alphabet filter
        if (selectedAlphabet && !itemName.startsWith(selectedAlphabet)) {
            isVisible = false;
        }

        // Check if the item matches the category from the URL
        if (urlCategory && itemCategory !== urlCategory) {
            isVisible = false;
        }

        if (isVisible) {
            visibleItems.push(item);
        }
    });

    // Apply sorting logic to the visible items
    if (selectedAlphabet) {
        visibleItems.sort((a, b) => a.dataset.name.localeCompare(b.dataset.name));
        document.getElementById('distanceFilter').value = ''; // Reset distance filter
        document.getElementById('ratingsFilter').value = ''; // Reset ratings filter
    } else if (selectedDistanceSort === 'nearest') {
        visibleItems.sort((a, b) => {
            const distanceA = parseFloat(a.dataset.distance) || Infinity;
            const distanceB = parseFloat(b.dataset.distance) || Infinity;
            return distanceA - distanceB;
        });
        document.getElementById('alphabetFilter').value = ''; // Reset alphabet filter
        document.getElementById('ratingsFilter').value = ''; // Reset ratings filter
    } else if (selectedDistanceSort === 'farthest') {
        visibleItems.sort((a, b) => {
            const distanceA = parseFloat(a.dataset.distance) || -Infinity;
            const distanceB = parseFloat(b.dataset.distance) || -Infinity;
            return distanceB - distanceA;
        });
        document.getElementById('alphabetFilter').value = ''; // Reset alphabet filter
        document.getElementById('ratingsFilter').value = ''; // Reset ratings filter
    } else if (selectedRatingsSort === 'highest') {
        visibleItems.sort((a, b) => {
            const ratingA = parseFloat(a.dataset.rating) || 0;
            const ratingB = parseFloat(b.dataset.rating) || 0;
            return ratingB - ratingA;
        });
        document.getElementById('alphabetFilter').value = ''; // Reset alphabet filter
        document.getElementById('distanceFilter').value = ''; // Reset distance filter
    } else if (selectedRatingsSort === 'lowest') {
        visibleItems.sort((a, b) => {
            const ratingA = parseFloat(a.dataset.rating) || 0;
            const ratingB = parseFloat(b.dataset.rating) || 0;
            return ratingA - ratingB;
        });
        document.getElementById('alphabetFilter').value = ''; // Reset alphabet filter
        document.getElementById('distanceFilter').value = ''; // Reset distance filter
    }

    // Hide all items first
    allItems.forEach(item => {
        item.style.display = 'none';
    });

    // Append and show the sorted visible items
    visibleItems.forEach(item => {
        item.style.display = ''; // Show the item
        container.appendChild(item);
    });

    // Display or hide the "No results" message
    if (visibleItems.length === 0) {
        noResultsMessage.style.display = 'block';
    } else {
        noResultsMessage.style.display = 'none';
    }

    // --- UPDATE SUMMARY COUNTS ---
    const openCount = visibleItems.filter(item => item.dataset.status === 'Open').length;
    const closedCount = visibleItems.filter(item => item.dataset.status === 'Closed').length;
    const allCount = visibleItems.length;

    document.getElementById('openCount').textContent = openCount;
    document.getElementById('closedCount').textContent = closedCount;
    document.getElementById('allCount').textContent = allCount;

    const currentShowingText = document.getElementById('currentShowingText');
    const activeFilters = [];
    if (urlCategory) activeFilters.push(`${urlCategory.charAt(0).toUpperCase() + urlCategory.slice(1)} establishments`);
    if (searchTerm) activeFilters.push(`results for "${searchTerm}"`);
    if (selectedStatus) activeFilters.push(selectedStatus);
    if (selectedAlphabet) activeFilters.push(`${selectedAlphabet.toUpperCase()}-starting`);
    if (selectedDistanceSort === "nearest") activeFilters.push("Nearest First");
    if (selectedDistanceSort === "farthest") activeFilters.push("Farthest First");
    if (selectedRatingsSort === "highest") activeFilters.push("Highest Ratings First");
    if (selectedRatingsSort === "lowest") activeFilters.push("Lowest Ratings First");

    currentShowingText.textContent = activeFilters.length === 0
        ? "Currently showing: All establishments"
        : "Currently showing: " + activeFilters.join(" & ");
}

// Logout Modal Logic
const showLogoutModalButton = document.getElementById('showLogoutModal');
const logoutModal = document.getElementById('logoutModal');
const cancelLogoutButton = document.getElementById('cancelLogout');

function showModal() {
    logoutModal.classList.remove('opacity-0', 'pointer-events-none');
    logoutModal.classList.add('opacity-100');
    const modalContent = logoutModal.querySelector('div');
    modalContent.classList.remove('-translate-y-4', 'scale-95');
    modalContent.classList.add('translate-y-0', 'scale-100');
}

function hideModal() {
    logoutModal.classList.remove('opacity-100');
    logoutModal.classList.add('opacity-0', 'pointer-events-none');
    const modalContent = logoutModal.querySelector('div');
    modalContent.classList.remove('translate-y-0', 'scale-100');
    modalContent.classList.add('-translate-y-4', 'scale-95');
}

if (showLogoutModalButton) showLogoutModalButton.addEventListener('click', showModal);
if (cancelLogoutButton) cancelLogoutButton.addEventListener('click', hideModal);

if (logoutModal) {
    logoutModal.addEventListener('click', (event) => {
        if (event.target === logoutModal) {
            hideModal();
        }
    });
}

// NEW: Profile Modal Logic
const showProfileModalButton = document.getElementById('showProfileModal');
const profileModal = document.getElementById('profileModal');
const cancelProfileButton = document.getElementById('cancelProfile');

function showProfileModal() {
    profileModal.classList.remove('opacity-0', 'pointer-events-none');
    profileModal.classList.add('opacity-100');
    const modalContent = profileModal.querySelector('div');
    modalContent.classList.remove('-translate-y-4', 'scale-95');
    modalContent.classList.add('translate-y-0', 'scale-100');
}

function hideProfileModal() {
    profileModal.classList.remove('opacity-100');
    profileModal.classList.add('opacity-0', 'pointer-events-none');
    const modalContent = profileModal.querySelector('div');
    modalContent.classList.remove('translate-y-0', 'scale-100');
    modalContent.classList.add('-translate-y-4', 'scale-95');
}

if (showProfileModalButton) showProfileModalButton.addEventListener('click', showProfileModal);
if (cancelProfileButton) cancelProfileButton.addEventListener('click', hideProfileModal);

if (profileModal) {
    profileModal.addEventListener('click', (event) => {
        if (event.target === profileModal) {
            hideProfileModal();
        }
    });
}

// Function to preview the selected image
function previewImage(event) {
    const input = event.target;
    const reader = new FileReader();
    reader.onload = function(){
        const output = document.getElementById('profileImagePreview');
        const defaultIcon = document.getElementById('profileDefaultIcon');
        if (output) {
            output.src = reader.result;
            output.style.display = 'block';
            if (defaultIcon) {
                defaultIcon.style.display = 'none';
            }
        } else {
            const profileImageContainer = document.querySelector('.w-24.h-24');
            profileImageContainer.innerHTML = `<img id="profileImagePreview" src="${reader.result}" alt="Profile Picture" class="w-full h-full object-cover">`;
            if (defaultIcon) {
                defaultIcon.style.display = 'none';
            }
        }
    };
    if (input.files[0]) {
        reader.readAsDataURL(input.files[0]);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const messages = document.querySelectorAll('.message');
    if (messages.length > 0) {
        messages.forEach((msg, index) => {
            setTimeout(() => {
                msg.classList.add('show');
            }, 200 * (index + 1));

            setTimeout(() => {
                msg.classList.remove('show');
            }, 5000 + (200 * (index + 1)));
        });
    }
});
// =========================MAP BUTTONS FUNCTIONS==================================

document.addEventListener("DOMContentLoaded", function () {
const toggleBtn = document.getElementById("toggleMapBtn");
const mapSection = document.getElementById("mapSection");
let mapInitialized = false;
let map;
let markers = [];
let userLocation = null;
let routingControl = null;
let userMarker = null;
let watchId = null;

toggleBtn.addEventListener("click", function () {
    mapSection.classList.toggle("active");
    toggleBtn.textContent = mapSection.classList.contains("active") ? "❌ Hide Map" : "🗺️ View Map";

    if (!mapInitialized) {
        // Initialize map
        map = L.map("establishmentsMap").setView([14.4128, 120.9813], 16);

        // Base layers
        const streetLayer = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "© OpenStreetMap"
        }).addTo(map);

        const terrainLayer = L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", {
            attribution: "© OpenTopoMap contributors"
        });

        const satelliteLayer = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
            attribution: "© Esri & contributors"
        });

        L.control.layers({
            "Street": streetLayer,
            "Terrain": terrainLayer,
            "Satellite": satelliteLayer
        }).addTo(map);

        // Add establishment markers
        const items = document.querySelectorAll(".food-establishment-item");
        let bounds = [];

        items.forEach(item => {
            const name = item.getAttribute("data-name");
            const lat = parseFloat(item.getAttribute("data-lat"));
            const lng = parseFloat(item.getAttribute("data-lng"));
            const image = item.querySelector(".food-image") ? item.querySelector(".food-image").src : "";

            if (!isNaN(lat) && !isNaN(lng)) {
                const icon = L.divIcon({
                    html: `<div style="width:40px;height:40px;border-radius:50%;overflow:hidden;border:2px solid #ffb400;">
                            <img src="${image}" style="width:100%;height:100%;object-fit:cover;">
                           </div>`,
                    className: ""
                });

                const marker = L.marker([lat, lng], { icon }).addTo(map);
                marker.bindPopup(`<strong>${name}</strong>`);
                markers.push({ name: name.toLowerCase(), marker: marker, lat: lat, lng: lng });
                bounds.push([lat, lng]);
            }
        });

        if (bounds.length > 0) {
            map.fitBounds(bounds, { padding: [50, 50] });
        }

        // ✅ FAST + ACCURATE LOCATION (with house zoom + all establishments fit)
        if (navigator.geolocation) {
            // One-time fast fetch para mabilis mag-appear
            navigator.geolocation.getCurrentPosition(
                function (position) {
                    const userLat = position.coords.latitude;
                    const userLng = position.coords.longitude;
                    userLocation = [userLat, userLng];

                    if (!userMarker) {
                        userMarker = L.circleMarker(userLocation, {
                            radius: 8,
                            fillColor: "#007bff",
                            color: "#0056b3",
                            weight: 2,
                            opacity: 1,
                            fillOpacity: 0.8
                        }).addTo(map);
                        userMarker.bindPopup("📍 You are here").openPopup();
                    } else {
                        userMarker.setLatLng(userLocation);
                    }

                    // Step 1: super zoom sa bahay agad
                    map.setView(userLocation, 21);

                    // Step 2: pagkatapos nun fit lahat (establishments + user)
                    bounds.push(userLocation);
                    setTimeout(() => {
                        map.fitBounds(bounds, { padding: [50, 50] });
                    }, 1500); // delay para kita muna bahay bago lahat
                },
                function (error) {
                    console.error("Geolocation failed: ", error);
                },
                { enableHighAccuracy: true, timeout: 3000, maximumAge: 0 }
            );

            // Continuous watch para updated palagi
            watchId = navigator.geolocation.watchPosition(
                function (position) {
                    const userLat = position.coords.latitude;
                    const userLng = position.coords.longitude;
                    userLocation = [userLat, userLng];

                    if (!userMarker) {
                        userMarker = L.circleMarker(userLocation, {
                            radius: 8,
                            fillColor: "#007bff",
                            color: "#0056b3",
                            weight: 2,
                            opacity: 1,
                            fillOpacity: 0.8
                        }).addTo(map);
                        userMarker.bindPopup("📍 You are here").openPopup();
                    } else {
                        userMarker.setLatLng(userLocation);
                    }

                    // lagi naka-zoom sa house level
                    map.setView(userLocation, 21);
                },
                function (error) {
                    console.error("Geolocation watch failed: ", error);
                },
                { enableHighAccuracy: true, timeout: 3000, maximumAge: 0 }
            );
        }

        // 🔎 Search bar inside map
        const mapSearchContainer = document.createElement("div");
        mapSearchContainer.innerHTML = `
            <input id="mapSearchInput" type="text" placeholder="Search establishments..."
                style="position:absolute;top:10px;left:50%;transform:translateX(-50%);
                       z-index:1000;padding:6px 12px;border-radius:20px;
                       border:1px solid #ccc;width:250px;">
        `;
        document.getElementById("establishmentsMap").appendChild(mapSearchContainer);

        const searchInput = document.getElementById("mapSearchInput");

        searchInput.addEventListener("keypress", function (e) {
            if (e.key === "Enter") {
                const query = this.value.toLowerCase();
                if (!query) return;

                const found = markers.find(m => m.name.includes(query));
                if (found) {
                    map.setView(found.marker.getLatLng(), 19);
                    let popupText = `<strong>${found.name}</strong>`;

                    // ✅ Compute distance
                    if (userLocation) {
                        const distance = map.distance(userLocation, [found.lat, found.lng]); // meters
                        const km = (distance / 1000).toFixed(2);
                        popupText += `<br>📏 Distance from you: ${km} km`;

                        // ✅ Draw route line from user to establishment
                        if (routingControl) {
                            map.removeControl(routingControl);
                        }
                        routingControl = L.Routing.control({
                            waypoints: [
                                L.latLng(userLocation[0], userLocation[1]),
                                L.latLng(found.lat, found.lng)
                            ],
                            lineOptions: {
                                styles: [{ color: "#ff5733", weight: 5 }]
                            },
                            createMarker: () => null,
                            addWaypoints: false,
                            draggableWaypoints: false,
                            fitSelectedRoutes: true
                        }).addTo(map);
                    }

                    found.marker.bindPopup(popupText).openPopup();
                }
            }
        });

        map.invalidateSize();
        mapInitialized = true;
    } else {
        setTimeout(() => {
            map.invalidateSize();
        }, 500);
    }
});
});

/* =======================================================
   BAGONG LOGIC PARA SA PROFILE DROPDOWN
   ======================================================= */
function toggleDropdown() {
    // I-toggle ang 'show' class sa dropdown menu
    document.getElementById("userDropdown").classList.toggle("show");
}

function openSettingsModal(event) {
    // Pigilan ang default action ng link (navigation)
    event.preventDefault(); 
    // Isara ang dropdown
    document.getElementById("userDropdown").classList.remove("show");
    // Ipakita ang modal
    document.getElementById("settingsModal").style.display = "block";
}

function closeSettingsModal() {
    // Itago ang modal
    document.getElementById("settingsModal").style.display = "none";
}

// Isara ang dropdown at modal kapag nag-click sa labas nito
window.onclick = function(event) {
    // Dropdown close logic
    if (!event.target.matches('.profile-image')) {
        var dropdowns = document.getElementsByClassName("dropdown-menu");
        for (let i = 0; i < dropdowns.length; i++) {
            var openDropdown = dropdowns[i];
            if (openDropdown.classList.contains('show')) {
                openDropdown.classList.remove('show');
            }
        }
    }
    
    // Modal close logic (kung ang na-click ay ang background ng modal)
    const modal = document.getElementById("settingsModal");
    if (event.target == modal) {
        modal.style.display = "none";
    }
}

// AJAX form submission logic (Para hindi mag-reload ang page)
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('profileUpdateForm');

    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();

            const formData = new FormData(form);
            const url = UPDATE_PROFILE_URL;

            fetch(url, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': formData.get('csrfmiddlewaretoken')
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('Profile updated successfully!');
                    closeSettingsModal();
                    // I-update ang profile picture sa header nang walang page reload
                    const profileImage = document.querySelector('.profile-image');
                    if (profileImage && data.profile_picture_url) {
                        profileImage.src = data.profile_picture_url + '?' + new Date().getTime(); // Idagdag ang timestamp para iwas cache
                    }
                    // Optional: I-update ang username input field kung bukas pa ang modal
                    document.getElementById('id_username').value = data.username;

                    // I-reload ang buong page kung masyadong kumplikado ang pag-update ng parts:
                    // window.location.reload(); 
                } else {
                    alert('Error updating profile: ' + data.errors);
                }
            })
            .catch(error => {
                console.error('Fetch Error:', error);
                alert('An unexpected error occurred.');
            });
        });
    }
});

// =====================================================PAYMENTS================================================
// your_app_name/static/js/kabsueats.js

// ... (existing functions like openPage, applyFilters, etc.)

/**
 * Global function to add an item to the cart via AJAX.
 * @param {number} itemId - ID of the MenuItem.
 * @param {number} quantity - Quantity to add.
 * @param {string} csrfToken - Django CSRF token.
 * @param {HTMLElement} [buttonElement=null] - The button clicked (for state/text management).
 * @param {string} [itemName='Item'] - Name of the item for alerts.
 * @param {string} [action='add'] - 'add' (default, for simple add) or 'replace' (for clearing cart first).
 * @returns {Promise<void>}
 */
window.addToCart = function(itemId, quantity, csrfToken, buttonElement = null, itemName = 'Item', action = 'add') {
    return new Promise((resolve, reject) => {
        
        // 1. Authentication Check
        if (typeof IS_USER_AUTHENTICATED === 'undefined' || !IS_USER_AUTHENTICATED) {
            if (confirm("You must log in to order. Go to Login page?")) {
                window.location.href = LOGIN_REGISTER_URL;
            }
            if (buttonElement) {
                buttonElement.disabled = false;
                buttonElement.innerHTML = buttonElement.dataset.originalText || '<i class="fas fa-cart-plus"></i> Add to Cart';
            }
            return reject(new Error("User not authenticated."));
        }

        // 2. Set Button State (if available)
        if (buttonElement) {
            buttonElement.dataset.originalText = buttonElement.innerHTML;
            buttonElement.disabled = true;
            buttonElement.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
        }

        // 3. Prepare Request
        const data = {
            item_id: itemId,
            quantity: quantity,
            action: action // Ipapasa sa views.py
        };

        fetch(ADD_TO_CART_URL, {
    method: 'POST',
    headers: {
        'X-CSRFToken': csrfToken,
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({ // <-- Tiyakin na ito ay tama!
        'menu_item_id': itemId, // itemId (dapat valid ID)
        'quantity': quantity    // quantity (dapat > 0)
    })
})
        .then(response => {
            // 4. Handle Conflict (Status 409)
            if (response.status === 409) { 
                return response.json().then(data => {
                    if (data.error_type === 'DIFFERENT_ESTABLISHMENT') {
                        // Prompt user to clear cart and retry recursively with 'replace' action
                        if (confirm(data.message)) {
                            // Recursive call with action = 'replace'
                            return window.addToCart(itemId, quantity, csrfToken, buttonElement, itemName, 'replace')
                                .then(resolve) 
                                .catch(reject); 
                        } else {
                            // User cancelled the operation
                            return Promise.reject(new Error("Cart operation cancelled by user."));
                        }
                    } 
                });
            } else if (!response.ok) {
                // Handle generic HTTP errors
                return response.json().catch(() => ({ message: 'Server error occurred.' })).then(errorData => {
                    throw new Error(errorData.message || 'Unknown network error.');
                });
            }
            return response.json();
        })
        .then(data => {
            // 5. Handle Success
            if (data.success) {
                if (typeof updateCartBadge === 'function') {
                    updateCartBadge(data.cart_count); // Update the visual cart badge
                }
                alert(data.message); // Success confirmation
                
                // Redirect if the button action was 'buy_now'
                if (buttonElement && buttonElement.dataset.action === 'buy_now') {
                    window.location.href = VIEW_CART_URL;
                }
                
                resolve();
            } else {
                // Failure due to server-side validation/logic error
                alert(`Failed to add item to cart: ${data.message}`);
                reject(new Error(data.message));
            }
        })
        .catch(error => {
            console.error('Add to Cart Error:', error);
            // Show alert only for non-user-cancelled errors
            if (error.message !== "Cart operation cancelled by user.") {
                alert(`An error occurred: ${error.message}`);
            }
            reject(error);
        })
        .finally(() => {
            // 6. Restore Button State (kung hindi nag-redirect)
            if (buttonElement && !window.location.href.includes(VIEW_CART_URL) && !window.location.href.includes(LOGIN_REGISTER_URL)) {
                buttonElement.disabled = false;
                buttonElement.innerHTML = buttonElement.dataset.originalText || '<i class="fas fa-cart-plus"></i> Add to Cart';
            }
        });
    });
};

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
// ... (remainder of kabsueats.js)