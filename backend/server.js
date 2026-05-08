const express    = require('express');
const http       = require('http');
const { Server } = require('socket.io');
const mqtt       = require('mqtt');
const path       = require('path');

const app    = express();
const server = http.createServer(app);
const io     = new Server(server); // WebSocket server for browser communication

// Serve the dashboard HTML to the browser
app.use(express.static(path.join(__dirname, '../frontend')));

// Connect to Mosquitto broker running on localhost
const mqttClient = mqtt.connect('mqtt://localhost:1883');

mqttClient.on('connect', () => {
    console.log('[Backend] Connected to Mosquitto broker');
    // Subscribe to all bus topics using + wildcard
    // campus/bus/bus_A/location, bus_B, bus_C all captured here
    mqttClient.subscribe('campus/bus/+/location', (err) => {
        if (!err) console.log('[Backend] Subscribed to campus/bus/+/location');
    });
});

mqttClient.on('error', (err) => {
    console.error('[Backend] MQTT error:', err.message);
});

// Every time a bus publishes a location update —
// parse it and instantly push it to all connected browsers via WebSocket
mqttClient.on('message', (topic, message) => {
    try {
        const data = JSON.parse(message.toString());
        console.log(`[Backend] ${data.bus_id} (${data.label}) → ${data.status} | lat:${data.lat} lon:${data.lon}`);
        io.emit('bus_update', data); // broadcast to all dashboard clients
    } catch (err) {
        console.error('[Backend] Bad message:', err.message);
    }
});

// Log when a browser connects or disconnects from the dashboard
io.on('connection', (socket) => {
    console.log('[Backend] Dashboard connected:', socket.id);
    socket.on('disconnect', () => {
        console.log('[Backend] Dashboard disconnected:', socket.id);
    });
});

server.listen(3000, () => {
    console.log('[Backend] Server running at http://localhost:3000');
});