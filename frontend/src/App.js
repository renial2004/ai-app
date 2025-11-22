import { useState, useEffect } from "react";
import "@/App.css";
import axios from "axios";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Loader2, Shield, AlertTriangle, Clock, History } from "lucide-react";
import { Toaster } from "@/components/ui/sonner";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [newsText, setNewsText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  const fetchHistory = async () => {
    try {
      const response = await axios.get(`${API}/history?limit=10`);
      setHistory(response.data);
    } catch (error) {
      console.error("Error fetching history:", error);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const analyzeNews = async () => {
    if (!newsText.trim() || newsText.length < 10) {
      toast.error("Please enter at least 10 characters of news content");
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const response = await axios.post(`${API}/predict`, {
        text: newsText
      });

      setResult(response.data);
      fetchHistory(); // Refresh history
      toast.success("Analysis complete!");
    } catch (error) {
      console.error("Error analyzing news:", error);
      toast.error(error.response?.data?.detail || "Failed to analyze news. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <Toaster position="top-right" richColors />
      
      {/* Header */}
      <div className="container mx-auto px-4 py-8">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <Shield className="w-12 h-12 text-indigo-600" />
            <h1 className="text-5xl font-bold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>
              Fake News Detector
            </h1>
          </div>
          <p className="text-lg text-gray-600" style={{ fontFamily: 'Inter, sans-serif' }}>
            Paste any news content and check authenticity using AI.
          </p>
        </div>

        {/* Main Card */}
        <Card className="max-w-4xl mx-auto shadow-2xl border-0 backdrop-blur-sm bg-white/90" data-testid="main-card">
          <CardHeader>
            <CardTitle className="text-2xl" style={{ fontFamily: 'Space Grotesk, sans-serif' }}>Analyze News Article</CardTitle>
            <CardDescription>Enter a news headline or article content below for analysis</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Input Section */}
            <div className="space-y-2">
              <Textarea
                data-testid="news-input-textarea"
                placeholder="Paste a news article here... (minimum 10 characters)"
                value={newsText}
                onChange={(e) => setNewsText(e.target.value)}
                className="min-h-[200px] text-base resize-none border-2 focus:border-indigo-400 transition-colors"
                style={{ fontFamily: 'Inter, sans-serif' }}
              />
              <div className="text-sm text-gray-500 text-right">
                {newsText.length} characters
              </div>
            </div>

            {/* Analyze Button */}
            <Button
              data-testid="analyze-button"
              onClick={analyzeNews}
              disabled={loading || newsText.length < 10}
              className="w-full h-12 text-lg font-semibold bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 transition-all duration-300 shadow-lg hover:shadow-xl"
              style={{ fontFamily: 'Space Grotesk, sans-serif' }}
            >
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  Analyzing...
                </>
              ) : (
                "Analyze"
              )}
            </Button>

            {/* Results Section */}
            {result && (
              <div 
                data-testid="result-section"
                className={`p-6 rounded-lg border-2 animate-in fade-in slide-in-from-bottom-4 duration-500 ${
                  result.label === "Fake" 
                    ? "bg-red-50 border-red-200" 
                    : "bg-green-50 border-green-200"
                }`}
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-3">
                    {result.label === "Fake" ? (
                      <AlertTriangle className="w-8 h-8 text-red-600" />
                    ) : (
                      <Shield className="w-8 h-8 text-green-600" />
                    )}
                    <Badge 
                      data-testid="result-label-badge"
                      className={`text-lg px-4 py-2 ${
                        result.label === "Fake" 
                          ? "bg-red-600 hover:bg-red-700" 
                          : "bg-green-600 hover:bg-green-700"
                      }`}
                      style={{ fontFamily: 'Space Grotesk, sans-serif' }}
                    >
                      {result.label} News
                    </Badge>
                  </div>
                  <div className="text-right">
                    <div className="text-sm text-gray-600">Confidence</div>
                    <div 
                      data-testid="confidence-score"
                      className="text-2xl font-bold"
                      style={{ fontFamily: 'Space Grotesk, sans-serif' }}
                    >
                      {(result.confidence * 100).toFixed(1)}%
                    </div>
                  </div>
                </div>
                
                <div className="space-y-2">
                  <div className="text-sm font-semibold text-gray-700">Analysis Explanation:</div>
                  <p data-testid="result-explanation" className="text-sm text-gray-700 leading-relaxed" style={{ fontFamily: 'Inter, sans-serif' }}>
                    {result.explanation}
                  </p>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* History Section */}
        <div className="max-w-4xl mx-auto mt-8">
          <Button
            data-testid="toggle-history-button"
            variant="outline"
            onClick={() => setShowHistory(!showHistory)}
            className="mb-4 border-2 hover:border-indigo-400 transition-colors"
          >
            <History className="mr-2 h-4 w-4" />
            {showHistory ? "Hide" : "Show"} Recent Predictions ({history.length})
          </Button>

          {showHistory && history.length > 0 && (
            <Card className="shadow-lg border-0 backdrop-blur-sm bg-white/90" data-testid="history-section">
              <CardHeader>
                <CardTitle style={{ fontFamily: 'Space Grotesk, sans-serif' }}>Prediction History</CardTitle>
                <CardDescription>Your recent news analyses</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {history.map((item, index) => (
                    <div
                      key={item.id || index}
                      data-testid={`history-item-${index}`}
                      className={`p-4 rounded-lg border-l-4 ${
                        item.label === "Fake" 
                          ? "bg-red-50 border-l-red-500" 
                          : "bg-green-50 border-l-green-500"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium truncate" style={{ fontFamily: 'Inter, sans-serif' }}>
                            {item.text.substring(0, 80)}...
                          </p>
                          <div className="flex items-center gap-2 mt-1">
                            <Clock className="w-3 h-3 text-gray-400" />
                            <span className="text-xs text-gray-500">
                              {formatDate(item.timestamp)}
                            </span>
                          </div>
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          <Badge 
                            variant="outline"
                            className={item.label === "Fake" ? "text-red-600 border-red-600" : "text-green-600 border-green-600"}
                          >
                            {item.label}
                          </Badge>
                          <span className="text-sm font-semibold">
                            {(item.confidence * 100).toFixed(0)}%
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Footer */}
        <div className="text-center mt-12 pb-8">
          <p className="text-sm text-gray-600" style={{ fontFamily: 'Inter, sans-serif' }}>
            Powered by Machine Learning (BERT model)
          </p>
          <p className="text-xs text-gray-500 mt-2">
            AI-powered fake news detection for informed reading
          </p>
        </div>
      </div>
    </div>
  );
}

export default App;