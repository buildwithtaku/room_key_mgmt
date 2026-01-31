// QR Code Scanner Handler
let scannedCode = '';
let scanTimeout;

document.addEventListener('DOMContentLoaded', function() {
    // Only activate scanner when user is logged in
    if (document.body.dataset.loggedIn === 'true') {
        activateScanner();
    }
});

function activateScanner() {
    document.addEventListener('keypress', handleScannerInput);
    console.log('QR Scanner activated');
}

function deactivateScanner() {
    document.removeEventListener('keypress', handleScannerInput);
    console.log('QR Scanner deactivated');
}

function handleScannerInput(e) {
    // Clear the timeout if it exists
    if (scanTimeout) {
        clearTimeout(scanTimeout);
    }
    
    // If Enter key is pressed, process the scanned code
    if (e.key === 'Enter') {
        if (scannedCode.trim()) {
            processQRCode(scannedCode.trim());
            scannedCode = '';
        }
        e.preventDefault();
        return;
    }
    
    // Ignore non-numeric characters (adjust if your student IDs include letters)
    if (e.key >= '0' && e.key <= '9') {
        scannedCode += e.key;
    }
    
    // Reset scanned code after 100ms of inactivity
    // (USB scanners type very fast, manual typing is slower)
    scanTimeout = setTimeout(() => {
        scannedCode = '';
    }, 100);
}

function processQRCode(studentId) {
    console.log('Processing QR code:', studentId);
    
    // Show loading indicator
    showNotification('Processing...', 'info');
    
    // Send to backend
    fetch('/scan', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ qr_data: studentId })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showNotification(data.message, 'success');
            // Reload page after 2 seconds to show updated logs
            setTimeout(() => {
                window.location.reload();
            }, 2000);
        } else {
            showNotification(data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while processing the QR code', 'error');
    });
}

function showNotification(message, type) {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 5px;
        color: white;
        font-weight: bold;
        z-index: 9999;
        animation: slideIn 0.3s ease-out;
    `;
    
    // Set background color based on type
    if (type === 'success') {
        notification.style.backgroundColor = '#28a745';
    } else if (type === 'error') {
        notification.style.backgroundColor = '#dc3545';
    } else {
        notification.style.backgroundColor = '#17a2b8';
    }
    
    document.body.appendChild(notification);
    
    // Remove after 5 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 5000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);