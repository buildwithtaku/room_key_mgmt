/**
 * Camera-based QR Code Scanner using jsQR
 * This script handles QR scanning for the key management system
 */

let video = null;
let canvas = null;
let canvasContext = null;
let scanning = false;
let animationFrameId = null;

document.addEventListener('DOMContentLoaded', function() {
    // Only activate scanner when user is logged in
    if (document.body.dataset.loggedIn === 'true') {
        setupCameraScanner();
    }
});

function setupCameraScanner() {
    // Create floating scan button
    const scannerBtn = document.createElement('button');
    scannerBtn.id = 'camera-scanner-btn';
    scannerBtn.className = 'btn btn-primary btn-lg floating-scan-btn';
    scannerBtn.innerHTML = '<i class="fa fa-camera"></i> Scan QR';
    scannerBtn.onclick = openScanner;
    
    document.body.appendChild(scannerBtn);
    
    // Create scanner modal
    createScannerModal();
    
    console.log('✅ Camera QR Scanner ready');
}

function createScannerModal() {
    const modal = `
        <div class="modal fade" id="scannerModal" tabindex="-1" role="dialog">
            <div class="modal-dialog modal-dialog-centered modal-lg" role="document">
                <div class="modal-content">
                    <div class="modal-header bg-dark text-white">
                        <h5 class="modal-title">
                            <i class="fa fa-qrcode"></i> Scan Student QR Code
                        </h5>
                        <button type="button" class="close text-white" data-dismiss="modal" onclick="closeScanner()">
                            <span>&times;</span>
                        </button>
                    </div>
                    <div class="modal-body p-0">
                        <div class="position-relative">
                            <video id="scanner-video" autoplay playsinline style="width: 100%; display: block; background: #000;"></video>
                            <canvas id="scanner-canvas" style="display: none;"></canvas>
                            
                            <!-- Scanning overlay -->
                            <div id="scan-overlay" class="scan-overlay">
                                <div class="scan-box">
                                    <div class="scan-line"></div>
                                </div>
                            </div>
                            
                            <!-- Status message -->
                            <div id="scanner-status" class="scanner-status">
                                <i class="fa fa-spinner fa-spin"></i> Initializing camera...
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-dismiss="modal" onclick="closeScanner()">
                            <i class="fa fa-times"></i> Close
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modal);
    
    // Add custom styles
    addScannerStyles();
    
    // Setup modal event handlers using jQuery
    $('#scannerModal').on('shown.bs.modal', function() {
        startCamera();
    });
    
    $('#scannerModal').on('hidden.bs.modal', function() {
        stopCamera();
    });
}

function addScannerStyles() {
    const style = document.createElement('style');
    style.textContent = `
        .floating-scan-btn {
            position: fixed;
            bottom: 30px;
            right: 30px;
            z-index: 999;
            border-radius: 50px;
            padding: 15px 30px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            font-weight: bold;
            background: #ac2525ff;
            border: none;
            transition: all 0.3s ease;
        }
        
        .floating-scan-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 16px rgba(0,0,0,0.4);
            background: #8b1e1e;
        }
        
        .scan-overlay {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            display: flex;
            justify-content: center;
            align-items: center;
            pointer-events: none;
        }
        
        .scan-box {
            width: 250px;
            height: 250px;
            border: 3px solid #00ff00;
            border-radius: 10px;
            position: relative;
            box-shadow: 0 0 0 2000px rgba(0,0,0,0.5);
        }
        
        .scan-box::before,
        .scan-box::after {
            content: '';
            position: absolute;
            width: 20px;
            height: 20px;
            border: 3px solid #00ff00;
        }
        
        .scan-box::before {
            top: -3px;
            left: -3px;
            border-right: none;
            border-bottom: none;
        }
        
        .scan-box::after {
            top: -3px;
            right: -3px;
            border-left: none;
            border-bottom: none;
        }
        
        .scan-line {
            position: absolute;
            width: 100%;
            height: 2px;
            background: linear-gradient(90deg, transparent, #00ff00, transparent);
            animation: scan 2s linear infinite;
        }
        
        @keyframes scan {
            0% { top: 0; }
            50% { top: 100%; }
            100% { top: 0; }
        }
        
        .scanner-status {
            position: absolute;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0,0,0,0.8);
            color: white;
            padding: 10px 20px;
            border-radius: 5px;
            font-weight: bold;
            z-index: 10;
        }
        
        .scanner-status.success {
            background: rgba(40, 167, 69, 0.9);
        }
        
        .scanner-status.error {
            background: rgba(220, 53, 69, 0.9);
        }
        
        .scanner-status.scanning {
            background: rgba(23, 162, 184, 0.9);
        }
    `;
    document.head.appendChild(style);
}

function openScanner() {
    $('#scannerModal').modal('show');
}

function closeScanner() {
    $('#scannerModal').modal('hide');
}

async function startCamera() {
    video = document.getElementById('scanner-video');
    canvas = document.getElementById('scanner-canvas');
    canvasContext = canvas.getContext('2d');
    
    const statusDiv = document.getElementById('scanner-status');
    
    try {
        // Request camera access with specific constraints
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { 
                facingMode: 'environment', // Use back camera on mobile
                width: { ideal: 1280 },
                height: { ideal: 720 }
            }
        });
        
        video.srcObject = stream;
        
        // Wait for video to be ready
        video.onloadedmetadata = () => {
            video.play();
            
            // Set canvas size to match video
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            
            statusDiv.className = 'scanner-status scanning';
            statusDiv.innerHTML = '<i class="fa fa-search"></i> Point camera at QR code...';
            
            scanning = true;
            requestAnimationFrame(tick);
            
            console.log('📷 Camera started successfully');
            console.log('Video dimensions:', video.videoWidth, 'x', video.videoHeight);
        };
        
    } catch (error) {
        console.error('❌ Camera access error:', error);
        statusDiv.className = 'scanner-status error';
        statusDiv.innerHTML = '<i class="fa fa-exclamation-triangle"></i> Camera access denied';
        
        alert('Unable to access camera. Please check permissions and try again.');
    }
}

function tick() {
    const statusDiv = document.getElementById('scanner-status');
    
    if (video.readyState === video.HAVE_ENOUGH_DATA && scanning) {
        // Draw video frame to canvas
        canvasContext.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Get image data from canvas
        const imageData = canvasContext.getImageData(0, 0, canvas.width, canvas.height);
        
        // Scan for QR code using jsQR
        const code = jsQR(imageData.data, imageData.width, imageData.height, {
            inversionAttempts: "dontInvert",
        });
        
        if (code && code.data) {
            console.log('✅ QR Code detected:', code.data);
            
            // Stop scanning
            scanning = false;
            
            // Update status
            statusDiv.className = 'scanner-status success';
            statusDiv.innerHTML = '<i class="fa fa-check-circle"></i> QR Code detected!';
            
            // Highlight the detected QR code
            drawQRCodeOutline(code);
            
            // Process the QR code
            setTimeout(() => {
                processQRCode(code.data);
            }, 500);
            
            return; // Stop the loop
        }
    }
    
    if (scanning) {
        animationFrameId = requestAnimationFrame(tick);
    }
}

function drawQRCodeOutline(code) {
    const canvas = document.getElementById('scanner-canvas');
    const ctx = canvas.getContext('2d');
    
    // Make canvas visible to show the outline
    canvas.style.display = 'block';
    canvas.style.position = 'absolute';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100%';
    canvas.style.height = 'auto';
    
    // Draw the QR code outline
    ctx.beginPath();
    ctx.moveTo(code.location.topLeftCorner.x, code.location.topLeftCorner.y);
    ctx.lineTo(code.location.topRightCorner.x, code.location.topRightCorner.y);
    ctx.lineTo(code.location.bottomRightCorner.x, code.location.bottomRightCorner.y);
    ctx.lineTo(code.location.bottomLeftCorner.x, code.location.bottomLeftCorner.y);
    ctx.closePath();
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#00ff00';
    ctx.stroke();
}

function stopCamera() {
    scanning = false;
    
    if (animationFrameId) {
        cancelAnimationFrame(animationFrameId);
        animationFrameId = null;
    }
    
    if (video && video.srcObject) {
        const tracks = video.srcObject.getTracks();
        tracks.forEach(track => track.stop());
        video.srcObject = null;
    }
    
    const canvas = document.getElementById('scanner-canvas');
    if (canvas) {
        canvas.style.display = 'none';
    }
    
    console.log('📷 Camera stopped');
}

function processQRCode(qrData) {
    const statusDiv = document.getElementById('scanner-status');
    
    console.log('Processing QR code:', qrData);
    
    statusDiv.className = 'scanner-status scanning';
    statusDiv.innerHTML = '<i class="fa fa-spinner fa-spin"></i> Processing Student ID: ' + qrData;
    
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
            // Success
            statusDiv.className = 'scanner-status success';
            statusDiv.innerHTML = '<i class="fa fa-check-circle"></i> ' + data.message;
            
            // Show success alert
            showAlert(data.message, 'success');
            
            // Close modal and reload after 2 seconds
            setTimeout(() => {
                closeScanner();
                window.location.reload();
            }, 2000);
        } else {
            // Error
            statusDiv.className = 'scanner-status error';
            statusDiv.innerHTML = '<i class="fa fa-exclamation-triangle"></i> ' + data.message;
            
            // Show error alert
            showAlert(data.message, 'danger');
            
            // Restart scanning after 3 seconds
            setTimeout(() => {
                const canvas = document.getElementById('scanner-canvas');
                if (canvas) {
                    canvas.style.display = 'none';
                    canvasContext.clearRect(0, 0, canvas.width, canvas.height);
                }
                
                statusDiv.className = 'scanner-status scanning';
                statusDiv.innerHTML = '<i class="fa fa-search"></i> Point camera at QR code...';
                
                scanning = true;
                requestAnimationFrame(tick);
            }, 3000);
        }
    })
    .catch(error => {
        console.error('❌ Error:', error);
        statusDiv.className = 'scanner-status error';
        statusDiv.innerHTML = '<i class="fa fa-exclamation-triangle"></i> Connection error';
        
        showAlert('An error occurred while processing the QR code', 'danger');
        
        // Restart scanning after 3 seconds
        setTimeout(() => {
            const canvas = document.getElementById('scanner-canvas');
            if (canvas) {
                canvas.style.display = 'none';
                canvasContext.clearRect(0, 0, canvas.width, canvas.height);
            }
            
            statusDiv.className = 'scanner-status scanning';
            statusDiv.innerHTML = '<i class="fa fa-search"></i> Point camera at QR code...';
            
            scanning = true;
            requestAnimationFrame(tick);
        }, 3000);
    });
}

function showAlert(message, type) {
    const alert = `
        <div class="alert alert-${type} alert-dismissible fade show position-fixed" 
             role="alert" 
             style="top: 20px; right: 20px; z-index: 9999; min-width: 300px; box-shadow: 0 4px 12px rgba(0,0,0,0.3);">
            ${message}
            <button type="button" class="close" data-dismiss="alert">
                <span>&times;</span>
            </button>
        </div>
    `;
    
    $('body').append(alert);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        $('.alert').fadeOut(function() {
            $(this).remove();
        });
    }, 5000);
}

// Expose closeScanner globally
window.closeScanner = closeScanner;