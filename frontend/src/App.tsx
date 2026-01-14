import { Chat } from './components/Chat';
import './styles/App.css';

function App() {
  return (
    <div className="app">
      <div style={{ display: 'flex', flexDirection: 'column', width: '100%', height: '100%' }}>
        <header className="app-header">
          <div>
            <div className="app-title">
              <span>🏥</span>
              <span>AI Benefit Analyzer</span>
            </div>
            <div style={{ fontSize: '14px', color: '#605e5c' }}>
              Multimodal RAG with GPT-4 Vision
            </div>
          </div>
        </header>
        <Chat />
      </div>
    </div>
  );
}

export default App;
