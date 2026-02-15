// Dismiss Alert Function
function dismissAlert(alertId) {
 const alertCard = document.querySelector(`[data-alert-id="${alertId}"]`);
 
 if (alertCard) {
 // Fade out animation
 alertCard.style.transition = 'all 0.3s ease';
 alertCard.style.opacity = '0';
 alertCard.style.transform = 'translateX(20px)';
 
 setTimeout(() => {
 alertCard.remove();
 
 // Check if no alerts left
 const remainingAlerts = document.querySelectorAll('.alert-card');
 if (remainingAlerts.length === 0) {
 showEmptyState();
 }
 
 // Update alert counts
 updateAlertCounts();
 }, 300);
 }
}

// Show Empty State
function showEmptyState() {
 const alertsContainer = document.querySelector('.alerts-container');
 if (alertsContainer) {
 alertsContainer.innerHTML = `
 <div class="empty-alerts">
 <div class="empty-icon">OK</div>
 <h3>All Clear!</h3>
 <p>You have dismissed all alerts. Keep up the good work managing your expenses!</p>
 </div>
 `;
 }
}

// Update Alert Counts
function updateAlertCounts() {
 const dangerAlerts = document.querySelectorAll('.alert-danger').length;
 const warningAlerts = document.querySelectorAll('.alert-warning').length;
 const infoAlerts = document.querySelectorAll('.alert-info').length;
 
 document.querySelector('.danger-count .count-number').textContent = dangerAlerts;
 document.querySelector('.warning-count .count-number').textContent = warningAlerts;
 document.querySelector('.info-count .count-number').textContent = infoAlerts;
}

// Page Load
console.log('Alerts page loaded');

