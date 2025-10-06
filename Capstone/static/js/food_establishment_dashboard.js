(function () {
    // This code handles the back button behavior to prevent accidental logouts.
    history.pushState(null, null, location.href);
    window.onpopstate = function () {
        if (confirm("Are you sure you want to log out?")) {
            window.location.href = "{% url 'logout_owner' %}"; // Redirect to the logout URL
        } else {
            history.go(1); // Stay on the current page
        }
    };
})();

// JavaScript for messages fade out and initial distance calculation
window.addEventListener('DOMContentLoaded', () => {
    const messages = document.querySelectorAll('.page-messages-list li');
    messages.forEach(msg => {
        setTimeout(() => {
            if (msg) {
                msg.style.transition = 'opacity 0.5s ease';
                msg.style.opacity = '0';
            }
        }, 4000);
        setTimeout(() => {
            if (msg) msg.remove();
        }, 4500);
    });
    // Call the function to display distance when the page loads
    getDistanceFromUser();
});

// Generic Modal functions
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.style.display = "flex";
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.style.display = "none";
}

// Close any custom modal when clicking outside of it
window.onclick = function(event) {
    if (event.target.classList.contains('custom-modal')) {
        event.target.style.display = "none";
    }
}

// Function to open owner profile image modal
function openProfileImageModal() {
    const profileImage = document.getElementById('profileImageView');
    const modalImage = document.getElementById('ownerModalImageView');
    if (profileImage && modalImage) {
        modalImage.src = profileImage.src;
        openModal('ownerProfileImageModal');
    }
}

// Function to open owner cover photo modal
function openCoverPhotoModal() {
    const coverPhoto = document.getElementById('storeCoverPhoto');
    const modalCoverView = document.getElementById('ownerModalCoverView');
    if (coverPhoto && modalCoverView) {
        modalCoverView.src = coverPhoto.src;
        openModal('ownerCoverPhotoModal');
    }
}

// Function to open the Edit Menu Item modal and populate it
function openEditModal(itemId) {
    const itemCard = document.querySelector(`.menu-item-card[data-item-id="${itemId}"]`);
    if (!itemCard) {
        console.error('Menu item card not found for ID:', itemId);
        return;
    }

    // Get item data from data attributes
    const name = itemCard.getAttribute('data-item-name');
    const description = itemCard.getAttribute('data-item-description');
    const price = itemCard.getAttribute('data-item-price');
    const isAvailable = itemCard.getAttribute('data-item-available') === 'true';
    const imageUrl = itemCard.getAttribute('data-item-image-url');

    // Set form action URL dynamically
    const form = document.getElementById('editMenuItemForm');
    if(form) form.action = `/edit_menu_item/${itemId}/`;

    // Populate the form fields
    document.getElementById('edit_item_id').value = itemId;
    document.getElementById('edit_item_name').value = name;
    document.getElementById('edit_item_description').value = description;
    document.getElementById('edit_item_price').value = price;
    document.getElementById('edit_item_is_available').value = isAvailable ? 'True' : 'False';

    // Display current image
    const currentImage = document.getElementById('edit_current_item_image');
    if (imageUrl && imageUrl !== 'None' && imageUrl.trim() !== '') {
        currentImage.src = imageUrl;
        currentImage.style.display = 'block';
    } else {
        currentImage.src = '';
        currentImage.style.display = 'none';
    }

    openModal('editMenuItemModal');
}

// Location and Map Functions
const cvsuBacoorLat = 14.412768522064322;
const cvsuBacoorLng = 120.98134883315522;
const cvsuCampusRadius = 500; // Radius in meters

let map;
let marker;
let cvsuRadiusCircle;
let messageTimeoutId;

 // Custom Icons for markers
const cvsuIcon = L.icon({
    iconUrl: 'https://cdn-icons-png.flaticon.com/512/2921/2921935.png',
    iconSize: [45, 45], iconAnchor: [22, 45], popupAnchor: [0, -40]
});
const previousLocationIcon = L.icon({
    iconUrl: 'https://cdn-icons-png.flaticon.com/512/3655/3655977.png',
    iconSize: [36, 36], iconAnchor: [18, 36], popupAnchor: [0, -30]
});
const newLocationIcon = L.icon({
    iconUrl: 'https://cdn-icons-png.flaticon.com/512/2776/2776067.png',
    iconSize: [36, 36], iconAnchor: [18, 36], popupAnchor: [0, -30]
});

function showCustomMessage(message, type = 'error') {
    const messageContainer = document.querySelector('.custom-message-box .page-messages-list');
    if (!messageContainer) return;

    // Clear existing messages of the same type to avoid spam
    const existingMsg = messageContainer.querySelector(`.custom-js-msg.${type}`);
    if(existingMsg) existingMsg.remove();
    
    const li = document.createElement('li');
    li.className = `${type} custom-js-msg`;
    li.textContent = message;
    messageContainer.appendChild(li);

    setTimeout(() => {
        li.style.transition = 'opacity 0.5s ease';
        li.style.opacity = '0';
    }, 3000);
    setTimeout(() => {
        li.remove();
    }, 3500);
}

function openLocationModal() {
    openModal('updateLocationModal');
    setTimeout(() => {
        const lat = document.getElementById('previous_lat').value;
        const lng = document.getElementById('previous_lng').value;
        initializeMap(lat, lng);
    }, 100);
}

function initializeMap(lat, lng) {
    if (map) map.remove();

    const defaultCoords = [cvsuBacoorLat, cvsuBacoorLng];
    let initialCoords = defaultCoords;
    let existingMarkerPlaced = false;
    const previousLocationInfoDiv = document.getElementById('previousLocationInfo');
    const hasValidPrevCoords = lat && lng && !isNaN(parseFloat(lat)) && !isNaN(parseFloat(lng));

    if (hasValidPrevCoords) {
        const existingLatLng = L.latLng(parseFloat(lat), parseFloat(lng));
        if (L.latLng(cvsuBacoorLat, cvsuBacoorLng).distanceTo(existingLatLng) <= cvsuCampusRadius) {
            initialCoords = [parseFloat(lat), parseFloat(lng)];
            existingMarkerPlaced = true;
        }
    }

    map = L.map('map').setView(initialCoords, 17);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap'
    }).addTo(map);

    L.marker([cvsuBacoorLat, cvsuBacoorLng], { icon: cvsuIcon, title: "Cavite State University - Bacoor Campus" }).addTo(map).bindPopup("<b>CvSU Bacoor Campus</b>").openPopup();
    cvsuRadiusCircle = L.circle([cvsuBacoorLat, cvsuBacoorLng], { radius: cvsuCampusRadius, color: 'red', fillColor: '#f03', fillOpacity: 0.2, weight: 1 }).addTo(map);

    if (existingMarkerPlaced) {
        L.marker(initialCoords, { icon: previousLocationIcon, title: "Previous Location" }).addTo(map).bindPopup("<b>Your Previous Location</b>");
        if (previousLocationInfoDiv) {
            previousLocationInfoDiv.innerHTML = `Your previous location: ${lat}, ${lng}`;
            previousLocationInfoDiv.style.display = 'block';
        }
        marker = L.marker(initialCoords, { icon: newLocationIcon, draggable: true }).addTo(map);
        marker.on('dragend', handleMarkerDrag);
    } else {
         showCustomMessage("Click on the map to pin your establishment's location.", "info");
         if (previousLocationInfoDiv) previousLocationInfoDiv.style.display = 'none';
    }

    map.on('click', handleMapClick);
    
    L.Control.geocoder({
        placeholder: 'Search for location...',
        defaultMarkGeocode: false
    }).on('markgeocode', handleGeocode).addTo(map);

    map.invalidateSize();
}

function handleMarkerDrag(e) {
    const pos = marker.getLatLng();
    if (cvsuRadiusCircle.getLatLng().distanceTo(pos) <= cvsuCampusRadius) {
        document.getElementById('id_latitude').value = pos.lat.toFixed(6);
        document.getElementById('id_longitude').value = pos.lng.toFixed(6);
        showCustomMessage("Location updated successfully!", "success");
    } else {
        showCustomMessage("Marker cannot be moved outside the CvSU campus radius.", "error");
        const prevLat = document.getElementById('id_latitude').value;
        const prevLng = document.getElementById('id_longitude').value;
        marker.setLatLng( (prevLat && prevLng) ? [prevLat, prevLng] : L.latLng(cvsuBacoorLat, cvsuBacoorLng) );
    }
}

function handleMapClick(e) {
    if (cvsuRadiusCircle.getLatLng().distanceTo(e.latlng) <= cvsuCampusRadius) {
        if (marker) {
            marker.setLatLng(e.latlng);
        } else {
            marker = L.marker(e.latlng, { icon: newLocationIcon, draggable: true }).addTo(map);
            marker.on('dragend', handleMarkerDrag);
        }
        document.getElementById('id_latitude').value = e.latlng.lat.toFixed(6);
        document.getElementById('id_longitude').value = e.latlng.lng.toFixed(6);
        showCustomMessage("Location pinned successfully!", "success");
    } else {
        showCustomMessage("Marker cannot be placed outside the CvSU campus radius.", "error");
    }
}

function handleGeocode(e) {
    const latlng = e.geocode.center;
    if (cvsuRadiusCircle.getLatLng().distanceTo(latlng) <= cvsuCampusRadius) {
        if (!marker) {
            marker = L.marker(latlng, { icon: newLocationIcon, draggable: true }).addTo(map).on('dragend', handleMarkerDrag);
        }
        marker.setLatLng(latlng);
        map.setView(latlng, 17);
        document.getElementById('id_latitude').value = latlng.lat.toFixed(6);
        document.getElementById('id_longitude').value = latlng.lng.toFixed(6);
        showCustomMessage("Location found and pinned!", "success");
    } else {
        showCustomMessage("Searched location is outside the CvSU campus radius.", "error");
    }
}

function focusOnCvSU() {
    if (map) map.setView([cvsuBacoorLat, cvsuBacoorLng], 17);
}

// Function to calculate distance using Haversine formula
function calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371e3; // metres
    const φ1 = lat1 * Math.PI/180;
    const φ2 = lat2 * Math.PI/180;
    const Δφ = (lat2-lat1) * Math.PI/180;
    const Δλ = (lon2-lon1) * Math.PI/180;

    const a = Math.sin(Δφ/2) * Math.sin(Δφ/2) + Math.cos(φ1) * Math.cos(φ2) * Math.sin(Δλ/2) * Math.sin(Δλ/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c; // in metres
}

// Function to get user's location and display distance
function getDistanceFromUser() {
    const distanceDisplay = document.getElementById('distanceDisplay');
    if (!distanceDisplay) return;
    if (!navigator.geolocation) {
        distanceDisplay.textContent = 'Geolocation is not supported by your browser.';
        return;
    }

    navigator.geolocation.getCurrentPosition(position => {
        const userLat = position.coords.latitude;
        const userLng = position.coords.longitude;
        const establishmentLat = parseFloat('{{ establishment.latitude|default:"0" }}');
        const establishmentLng = parseFloat('{{ establishment.longitude|default:"0" }}');

        if (establishmentLat !== 0 && establishmentLng !== 0) {
            const distanceInMeters = calculateDistance(userLat, userLng, establishmentLat, establishmentLng);
            let distanceText = (distanceInMeters >= 1000)
                ? (distanceInMeters / 1000).toFixed(2) + ' km away'
                : distanceInMeters.toFixed(0) + ' m away';
            distanceDisplay.textContent = `Distance from you: ${distanceText}`;
        } else {
            distanceDisplay.textContent = 'Distance: Not available (store location not set).';
        }
    }, () => {
        distanceDisplay.textContent = 'Distance: Unable to get your location.';
    });
}