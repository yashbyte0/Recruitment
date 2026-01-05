/**
 * Deployment Recommendations Page
 */
'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { recommendationsApi, deploymentsApi } from '@/lib/api';
import { DeploymentRecommendation, DeploymentRequest } from '@/lib/types';

export default function RecommendationsPage() {
  const params = useParams();
  const router = useRouter();
  const [recommendations, setRecommendations] = useState<DeploymentRecommendation[]>([]);
  const [request, setRequest] = useState<DeploymentRequest | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    loadRequest();
    loadRecommendations();
  }, [params.id]);

  const loadRequest = async () => {
    const result = await deploymentsApi.get(params.id as string);
    if (result.data) {
      setRequest(result.data);
    }
  };

  const loadRecommendations = async () => {
    setLoading(true);
    const result = await recommendationsApi.get(params.id as string);
    if (result.data && 'recommendations' in result.data) {
      setRecommendations(result.data.recommendations);
    } else if (result.data) {
      setRecommendations(Array.isArray(result.data) ? result.data : []);
    }
    setLoading(false);
  };

  const generateRecommendations = async () => {
    setGenerating(true);
    const result = await recommendationsApi.generate(params.id as string);
    if (result.data) {
      setRecommendations(Array.isArray(result.data) ? result.data : []);
    }
    setGenerating(false);
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-50';
    if (score >= 60) return 'text-yellow-600 bg-yellow-50';
    return 'text-red-600 bg-red-50';
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center">
            <div>
              <button
                onClick={() => router.back()}
                className="text-gray-600 hover:text-gray-800 mb-2"
              >
                &larr; Back
              </button>
              <h1 className="text-3xl font-bold text-gray-900">Deployment Recommendations</h1>
              {request && (
                <p className="text-gray-600 mt-2">
                  {request.request_name} - {request.location_name}
                </p>
              )}
            </div>
            <button
              onClick={generateRecommendations}
              disabled={generating}
              className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400"
            >
              {generating ? 'Generating...' : 'Generate Recommendations'}
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <p className="text-gray-600 mb-6">{recommendations.length} candidate(s) matched</p>

        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading recommendations...</p>
          </div>
        ) : recommendations.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-lg shadow">
            <p className="text-gray-500">No recommendations found. Click "Generate Recommendations" to find suitable candidates.</p>
          </div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2">
            {recommendations.map((rec) => (
              <div key={rec.id} className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
                {/* Header with Match Score */}
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h3 className="text-xl font-semibold text-gray-900">
                      {rec.candidate?.name || 'Unknown'}
                    </h3>
                    <p className="text-gray-600">{rec.candidate?.rank.replace(/_/g, ' ')}</p>
                  </div>
                  <div className={`px-4 py-2 rounded-full font-bold ${getScoreColor(rec.match_score)}`}>
                    {rec.match_score.toFixed(1)}%
                  </div>
                </div>

                {/* Quick Stats */}
                <div className="grid grid-cols-3 gap-4 mb-4 text-center">
                  <div className="bg-gray-50 rounded p-2">
                    <p className="text-xs text-gray-500">Experience</p>
                    <p className="font-semibold">{rec.candidate?.experience_years || 0} years</p>
                  </div>
                  <div className="bg-gray-50 rounded p-2">
                    <p className="text-xs text-gray-500">Age</p>
                    <p className="font-semibold">{rec.candidate?.age || 0}</p>
                  </div>
                  <div className="bg-gray-50 rounded p-2">
                    <p className="text-xs text-gray-500">Status</p>
                    <p className="font-semibold text-green-600">{rec.candidate?.current_status?.replace(/_/g, ' ') || 'N/A'}</p>
                  </div>
                </div>

                {/* Score Breakdown */}
                {rec.match_reasons?.score_breakdown && (
                  <div className="border-t pt-4">
                    <h4 className="text-sm font-semibold text-gray-700 mb-3">Match Breakdown</h4>
                    <div className="space-y-2">
                      {Object.entries(rec.match_reasons.score_breakdown).map(([key, value]) => (
                        <div key={key} className="flex items-center justify-between">
                          <span className="text-sm text-gray-600 capitalize">
                            {key.replace(/_/g, ' ')}
                          </span>
                          <div className="flex items-center gap-2">
                            <div className="w-32 bg-gray-200 rounded-full h-2">
                              <div
                                className="bg-blue-600 h-2 rounded-full"
                                style={{ width: `${Math.min(value as number, 100)}%` }}
                              ></div>
                            </div>
                            <span className="text-sm font-medium w-10 text-right">
                              {(value as number).toFixed(1)}%
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex gap-2 mt-4 pt-4 border-t">
                  <button className="flex-1 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm">
                    Deploy Candidate
                  </button>
                  <button className="px-4 py-2 border border-gray-300 rounded hover:bg-gray-50 text-sm">
                    View Profile
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
