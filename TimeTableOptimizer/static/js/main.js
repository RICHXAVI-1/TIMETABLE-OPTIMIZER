document.addEventListener('DOMContentLoaded', function() {
    // Enable all tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Auto-close alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
    
    // Time input validation
    const timeInputs = document.querySelectorAll('input[type="time"]');
    timeInputs.forEach(input => {
        input.addEventListener('change', function() {
            validateTimeInput(this);
        });
    });
    
    // Handle selectAll checkboxes if any
    const selectAllCheckboxes = document.querySelectorAll('.select-all-checkbox');
    selectAllCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            const checkboxGroup = this.dataset.group;
            const checkboxes = document.querySelectorAll(`input[type="checkbox"][data-group="${checkboxGroup}"]:not(.select-all-checkbox)`);
            
            checkboxes.forEach(cb => {
                cb.checked = this.checked;
            });
        });
    });
});

function validateTimeInput(input) {
    const timeValue = input.value;
    const timePattern = /^([01]?[0-9]|2[0-3]):[0-5][0-9]$/;
    
    if (!timePattern.test(timeValue)) {
        input.setCustomValidity('Please enter a valid time in 24-hour format (HH:MM)');
    } else {
        input.setCustomValidity('');
    }
}

// Function to format time (e.g., "08:00" to "8:00 AM")
function formatTimeForDisplay(timeStr) {
    const [hours, minutes] = timeStr.split(':');
    const hour = parseInt(hours, 10);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const hour12 = hour % 12 || 12;
    return `${hour12}:${minutes} ${ampm}`;
}

// Function to parse time string to Date object
function parseTimeString(timeStr) {
    const [hours, minutes] = timeStr.split(':');
    const date = new Date();
    date.setHours(parseInt(hours, 10));
    date.setMinutes(parseInt(minutes, 10));
    return date;
}

// Function to get random color based on string (for consistent course colors)
function stringToColor(str) {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
        hash = str.charCodeAt(i) + ((hash << 5) - hash);
    }
    
    const colors = [
        '#4285F4', '#EA4335', '#FBBC05', '#34A853', // Google colors
        '#3498db', '#e74c3c', '#2ecc71', '#f39c12', // Flat UI colors
        '#9b59b6', '#1abc9c', '#d35400', '#c0392b',
        '#16a085', '#27ae60', '#2980b9', '#8e44ad',
        '#2c3e50', '#f1c40f', '#e67e22', '#7f8c8d'
    ];
    
    return colors[Math.abs(hash) % colors.length];
}
