import { Link } from 'react-router-dom';
import { HiOutlineDocumentText, HiOutlineMicrophone, HiOutlineVideoCamera, HiOutlineChatBubbleLeftRight } from 'react-icons/hi2';

const features = [
  { icon: HiOutlineDocumentText, title: 'PDF Analysis', desc: 'Upload PDFs and ask AI questions about the content' },
  { icon: HiOutlineMicrophone, title: 'Audio Transcription', desc: 'Transcribe audio files with word-level timestamps' },
  { icon: HiOutlineVideoCamera, title: 'Video Intelligence', desc: 'Extract insights and navigate video by topic' },
  { icon: HiOutlineChatBubbleLeftRight, title: 'AI Chat', desc: 'Real-time streaming answers powered by LLM' },
];

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Navbar */}
      <nav className="fixed top-0 w-full z-50 glass-card border-b border-dark-700/50 rounded-none px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <h1 className="text-xl font-bold gradient-text">DocQA</h1>
          <div className="flex gap-3">
            <Link to="/login" className="btn-secondary text-sm">Sign In</Link>
            <Link to="/register" className="btn-primary text-sm">Get Started</Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-6">
        <div className="max-w-4xl mx-auto text-center animate-fade-in">
          <div className="inline-block px-4 py-1.5 rounded-full bg-primary-500/10 border border-primary-500/20 text-primary-400 text-sm font-medium mb-6">
            AI-Powered Document Intelligence
          </div>
          <h2 className="text-5xl md:text-6xl font-bold mb-6 leading-tight">
            Ask Questions About <br />
            <span className="gradient-text">Any Document or Media</span>
          </h2>
          <p className="text-dark-300 text-lg md:text-xl max-w-2xl mx-auto mb-10 leading-relaxed">
            Upload PDFs, audio, or video files and interact with an AI chatbot
            that understands your content. Get summaries, answers, and timestamps instantly.
          </p>
          <div className="flex gap-4 justify-center">
            <Link to="/register" className="btn-primary text-lg px-8 py-3">
              Start Free →
            </Link>
            <a href="#features" className="btn-secondary text-lg px-8 py-3">
              Learn More
            </a>
          </div>
        </div>

        {/* Glow effect */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[600px] bg-primary-500/10 rounded-full blur-[120px] pointer-events-none" />
      </section>

      {/* Features */}
      <section id="features" className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <h3 className="text-3xl font-bold text-center mb-12">
            Everything You Need
          </h3>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((f, i) => (
              <div key={i} className="glass-card-hover p-6 animate-slide-up" style={{ animationDelay: `${i * 100}ms` }}>
                <f.icon className="w-10 h-10 text-primary-400 mb-4" />
                <h4 className="text-lg font-semibold mb-2">{f.title}</h4>
                <p className="text-dark-400 text-sm leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-dark-800 py-8 px-6 text-center text-dark-500 text-sm">
        DocQA — AI-Powered Document & Multimedia Q&A Platform
      </footer>
    </div>
  );
}
