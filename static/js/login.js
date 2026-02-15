// Login form handling
document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }
});

function handleLogin(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const email = formData.get('email');
    const password = formData.get('password');
    
    // Basic validation
    if (!email || !password) {
        showLoginMessage('Please enter both email and password', 'error');
        return;
    }
    
    // Submit login
    submitLogin(formData);
}

function submitLogin(formData) {
    showLoginMessage('Logging in...', 'success');
    
    fetch('/login', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showLoginMessage('Login successful! Redirecting...', 'success');
            setTimeout(() => {
                window.location.href = '/dashboard';
            }, 1500);
        } else {
            showLoginMessage(data.message, 'error');
        }
    })
    .catch(error => {
        showLoginMessage('Login failed. Please try again.', 'error');
        console.error('Error:', error);
    });
}

function showLoginMessage(text, type) {
    const messageDiv = document.getElementById('loginMessage');
    messageDiv.textContent = text;
    messageDiv.className = 'message ' + type;
    messageDiv.style.display = 'block';
}
