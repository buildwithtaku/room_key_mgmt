// Camera-based QR Code Scanner for Testing
let videoStream = null;
let scannerActive = false;
let scanningInterval = null;

document.addEventListener('DOMContentLoaded', function() {
    // Only activate scanner when user is logged in
    if (document.body.dataset.loggedIn === 'true') {
        setupCameraScanner();
    }
});

function setupCameraScanner() {
    // Create scanner button
    const scannerBtn = document.createElement('button');
    scannerBtn.id = 'camera-scanner-btn';
    scannerBtn.className = 'btn btn-primary camera-scanner-btn';
    scannerBtn.innerHTML = '📷 Scan QR Code';
    scannerBtn.onclick = toggleScanner;
    
    // Add button to page (adjust position as needed)
    document.body.appendChild(scannerBtn);
    
    // Create scanner modal
    createScannerModal();
    
    console.log('Camera QR Scanner ready');
}

function createScannerModal() {
    const modal = document.createElement('div');
    modal.id = 'scanner-modal';
    modal.className = 'scanner-modal';
    modal.innerHTML = `
        <div class="scanner-modal-content">
            <div class="scanner-header">
                <h2>Scan Student QR Code</h2>
                <button class="close-btn" onclick="closeScanner()">&times;</button>
            </div>
            <div class="scanner-body">
                <video id="scanner-video" autoplay playsinline></video>
                <canvas id="scanner-canvas" style="display:none;"></canvas>
                <div id="scanner-status">Initializing camera...</div>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    
    // Add styles
    addScannerStyles();
}

function addScannerStyles() {
    const style = document.createElement('style');
    style.textContent = `
        .camera-scanner-btn {
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 15px 25px;
            font-size: 16px;
            border: none;
            border-radius: 50px;
            background: #007bff;
            color: white;
            cursor: pointer;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            z-index: 999;
            transition: all 0.3s ease;
        }
        
        .camera-scanner-btn:hover {
            background: #0056b3;
            transform: translateY(-2px);
            box-shadow: 0 6px 8px rgba(0,0,0,0.15);
        }
        
        .scanner-modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.8);
            z-index: 9999;
            justify-content: center;
            align-items: center;
        }
        
        .scanner-modal.active {
            display: flex;
        }
        
        .scanner-modal-content {
            background: white;
            border-radius: 10px;
            padding: 20px;
            max-width: 90%;
            max-height: 90%;
            overflow: auto;
        }
        
        .scanner-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            border-bottom: 2px solid #eee;
            padding-bottom: 10px;
        }
        
        .scanner-header h2 {
            margin: 0;
            color: #333;
        }
        
        .close-btn {
            background: none;
            border: none;
            font-size: 30px;
            cursor: pointer;
            color: #666;
            padding: 0;
            width: 40px;
            height: 40px;
            line-height: 40px;
            text-align: center;
        }
        
        .close-btn:hover {
            color: #000;
        }
        
        .scanner-body {
            text-align: center;
        }
        
        #scanner-video {
            max-width: 100%;
            max-height: 60vh;
            border-radius: 8px;
            background: #000;
        }
        
        #scanner-status {
            margin-top: 15px;
            padding: 10px;
            border-radius: 5px;
            font-weight: bold;
        }
        
        #scanner-status.scanning {
            background: #d4edda;
            color: #155724;
        }
        
        #scanner-status.error {
            background: #f8d7da;
            color: #721c24;
        }
        
        #scanner-status.success {
            background: #cce5ff;
            color: #004085;
        }
        
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 5px;
            color: white;
            font-weight: bold;
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
            max-width: 400px;
        }
        
        .notification-success {
            background: #28a745;
        }
        
        .notification-error {
            background: #dc3545;
        }
        
        .notification-info {
            background: #17a2b8;
        }
        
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
}

function toggleScanner() {
    const modal = document.getElementById('scanner-modal');
    if (scannerActive) {
        closeScanner();
    } else {
        modal.classList.add('active');
        startCamera();
    }
}

function closeScanner() {
    const modal = document.getElementById('scanner-modal');
    modal.classList.remove('active');
    stopCamera();
}

async function startCamera() {
    const video = document.getElementById('scanner-video');
    const status = document.getElementById('scanner-status');
    
    try {
        // Request camera access
        videoStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment' } // Use back camera on mobile
        });
        
        video.srcObject = videoStream;
        scannerActive = true;
        
        // Wait for video to load
        video.onloadedmetadata = () => {
            video.play();
            status.textContent = 'Point camera at QR code...';
            status.className = 'scanning';
            startScanning();
        };
        
    } catch (error) {
        console.error('Camera access error:', error);
        status.textContent = 'Camera access denied. Please allow camera permissions.';
        status.className = 'error';
        scannerActive = false;
    }
}

function stopCamera() {
    if (videoStream) {
        videoStream.getTracks().forEach(track => track.stop());
        videoStream = null;
    }
    if (scanningInterval) {
        clearInterval(scanningInterval);
        scanningInterval = null;
    }
    scannerActive = false;
}

function startScanning() {
    const video = document.getElementById('scanner-video');
    const canvas = document.getElementById('scanner-canvas');
    const ctx = canvas.getContext('2d');
    
    // Scan every 300ms
    scanningInterval = setInterval(() => {
        if (video.readyState === video.HAVE_ENOUGH_DATA) {
            // Set canvas size to match video
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            
            // Draw video frame to canvas
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            
            // Get image data
            const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
            
            // Scan for QR code using jsQR
            const code = jsQR(imageData.data, imageData.width, imageData.height);
            
            if (code) {
                console.log('QR Code detected:', code.data);
                processQRCode(code.data);
                closeScanner();
            }
        }
    }, 300);
}

function processQRCode(qrData) {
    const status = document.getElementById('scanner-status');
    status.textContent = 'QR Code detected! Processing...';
    status.className = 'success';
    
    console.log('Processing QR code:', qrData);
    
    // Show loading notification
    showNotification('Processing student ID: ' + qrData, 'info');
    
    // Send to backend
    fetch('/scan', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ qr_data: qrData })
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
    // Remove any existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(n => n.remove());
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    // Remove after 5 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    }, 5000);
}

// Expose closeScanner globally for the close button
window.closeScanner = closeScanner;