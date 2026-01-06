const express = require('express');
const cors = require('cors');
const { createServer } = require('node:http');
const { join } = require('node:path');
const { Server } = require('socket.io');

const port = process.env.IOT_NODE_PORT || 3001;

const prefix_route = process.env.IOT_NODE_PREFIX_ROUTE || "";

const io_path = `${prefix_route}/socket.io`;

const app = express();
app.use(express.json())
const server = createServer(app);
const io = new Server(server, {
	path: io_path,
  cors: {
    origin: [
      "https://fortaingenieria.pe",
      "http://fortaingenieria.pe",
      "http://localhost:3000",
      "http://localhost:3103",
    ],
  }
});

app.use(cors({origin: [
  "https://fortaingenieria.pe",
  "http://fortaingenieria.pe",
  "https://www.fortaingenieria.pe",
  "http://www.fortaingenieria.pe",
  "http://localhost",
  "http://localhost:3000",
  "http://localhost:3103",
]}))

io.on('connection', (socket) => {
  socket.on('chat message', (msg) => {
    io.emit('chat message', msg);
  });
});

app.post(prefix_route+"/update_source", (req, res) => {
  io.emit("data_source:updated", req.body)
  res.json({"status": "ok"})
})

app.get(prefix_route+"/ok", (req, res) => {
  res.json({"status": "ok"})
})

app.get(prefix_route+'/', (req, res) => {
  res.send(`
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <title>Socket.IO chat</title>
  <style>
      body { margin: 0; padding-bottom: 3rem; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }

      #form { background: rgba(0, 0, 0, 0.15); padding: 0.25rem; position: fixed; bottom: 0; left: 0; right: 0; display: flex; height: 3rem; box-sizing: border-box; backdrop-filter: blur(10px); }
      #input { border: none; padding: 0 1rem; flex-grow: 1; border-radius: 2rem; margin: 0.25rem; }
      #input:focus { outline: none; }
      #form > button { background: #333; border: none; padding: 0 1rem; margin: 0.25rem; border-radius: 3px; outline: none; color: #fff; }

      #messages { list-style-type: none; margin: 0; padding: 0; }
      #messages > li { padding: 0.5rem 1rem; }
      #messages > li:nth-child(odd) { background: #efefef; }
  </style>
</head>
<body>
  <ul id="messages"></ul>
  <form id="form" action="">
    <input id="input" autocomplete="off" /><button>Send</button>
  </form>
  <script src="https://unpkg.com/socket.io-client@4.7.5/dist/socket.io.min.js"></script>
  <script>
    const socket = io({path: "${io_path}"});

    const form = document.getElementById('form');
    const input = document.getElementById('input');
    const messages = document.getElementById('messages');

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      if (input.value) {
        socket.emit('chat message', input.value);
        input.value = '';
      }
    });

    socket.on('chat message', (msg) => {
      const item = document.createElement('li');
      item.textContent = msg;
      messages.appendChild(item);
      window.scrollTo(0, document.body.scrollHeight);
    });
  </script>
</body>
</html>
  `);
});

server.listen(port, () => {
  console.log('server running at http://localhost:'+port);
});
