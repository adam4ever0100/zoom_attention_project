// Zoom Meeting SDK Integration
const ZoomMeetingSDK = window.ZoomMtg;

// Configure the SDK
ZoomMeetingSDK.setZoomJSLib('https://source.zoom.us/2.18.0/lib', '/av');
ZoomMeetingSDK.preLoadWasm();
ZoomMeetingSDK.prepareWebSDK();

// Meeting configuration will be passed from Flask
let meetingConfig = {
    sdkKey: '',
    signature: '',
    meetingNumber: '',
    userName: '',
    userEmail: '',
    passWord: '',
    role: 0 // 0 for participant, 1 for host
};

// Function to join meeting
function joinMeeting(config) {
    meetingConfig = config;

    ZoomMeetingSDK.init({
        leaveUrl: '/teacher',
        success: (success) => {
            console.log('Init Success', success);

            ZoomMeetingSDK.join({
                sdkKey: meetingConfig.sdkKey,
                signature: meetingConfig.signature,
                meetingNumber: meetingConfig.meetingNumber,
                userName: meetingConfig.userName,
                userEmail: meetingConfig.userEmail,
                passWord: meetingConfig.passWord,
                tk: '',
                success: (success) => {
                    console.log('Join Success', success);

                    // Start capturing video for attention detection
                    startVideoCapture();
                },
                error: (error) => {
                    console.error('Join Error', error);
                    alert('Failed to join meeting: ' + error.reason);
                }
            });
        },
        error: (error) => {
            console.error('Init Error', error);
            alert('Failed to initialize Zoom SDK: ' + error.reason);
        }
    });
}

// Function to start video capture for attention monitoring
function startVideoCapture() {
    console.log('Starting video capture for attention monitoring...');

    // Get video element from Zoom SDK
    const videoElement = document.querySelector('video');

    if (videoElement) {
        // Create canvas for frame capture
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');

        // Set canvas size to match video
        canvas.width = videoElement.videoWidth;
        canvas.height = videoElement.videoHeight;

        // Capture frames periodically and send to backend
        setInterval(() => {
            ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);

            // Convert to base64 and send to Flask backend
            const imageData = canvas.toDataURL('image/jpeg', 0.8);
            sendFrameToBackend(imageData);
        }, 1000); // Capture every 1 second
    }
}

// Function to send captured frame to Flask backend for processing
function sendFrameToBackend(imageData) {
    fetch('/process_frame', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            frame: imageData,
            timestamp: Date.now()
        })
    })
    .then(response => response.json())
    .then(data => {
        console.log('Attention Score:', data.attention_score);
    })
    .catch(error => {
        console.error('Error sending frame:', error);
    });
}

// Expose joinMeeting globally
window.joinZoomMeeting = joinMeeting;