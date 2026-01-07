from flask import Flask, request, jsonify
import numpy as np
import time
import json
from datetime import datetime

app = Flask(__name__)

# Global model: simple logistic regression for binary MNIST (0 vs 1)
# 784 pixels + 1 bias = 785 weights
global_weights = np.random.randn(785) * 0.01
global_bias = 0.0

# Logging
round_number = 0
results_log = []

@app.route('/get_model', methods=['GET'])
def get_model():
    """ESP32 downloads current global model"""
    global global_weights, global_bias
    
    # Convert to list for JSON serialization
    response = {
        'weights': global_weights.tolist(),
        'bias': float(global_bias),
        'round': round_number
    }
    
    print(f"[{datetime.now()}] ESP32 downloaded model (round {round_number})")
    return jsonify(response)

@app.route('/upload_gradient', methods=['POST'])
def upload_gradient():
    """ESP32 uploads computed gradient"""
    global global_weights, global_bias, round_number
    
    try:
        data = request.get_json()
        
        # Extract gradient
        gradient_weights = np.array(data['gradient_weights'])
        gradient_bias = float(data['gradient_bias'])
        
        # Record timing
        client_time = data.get('training_time_ms', 0)
        
        # Apply gradient (simple SGD)
        learning_rate = 0.01
        global_weights -= learning_rate * gradient_weights
        global_bias -= learning_rate * gradient_bias
        
        round_number += 1
        
        # Log results
        log_entry = {
            'round': round_number,
            'timestamp': datetime.now().isoformat(),
            'client_time_ms': client_time
        }
        results_log.append(log_entry)
        
        print(f"[{datetime.now()}] Round {round_number} completed. Client time: {client_time}ms")
        
        return jsonify({
            'status': 'success',
            'round': round_number,
            'message': 'Gradient applied'
        })
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/results', methods=['GET'])
def get_results():
    """View training log"""
    return jsonify(results_log)

@app.route('/reset', methods=['POST'])
def reset():
    """Reset training"""
    global global_weights, global_bias, round_number, results_log
    global_weights = np.random.randn(785) * 0.01
    global_bias = 0.0
    round_number = 0
    results_log = []
    print("Model reset!")
    return jsonify({'status': 'reset complete'})

if __name__ == '__main__':
    print("=" * 50)
    print("EdgeFL Parameter Server Starting...")
    print("=" * 50)
    # Run on all network interfaces so ESP32 can connect
    app.run(host='0.0.0.0', port=6000, debug=True)