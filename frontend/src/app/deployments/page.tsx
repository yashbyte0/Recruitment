/**
 * Deployment Requests List Page
 */
'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { deploymentsApi } from '@/lib/api';
import { DeploymentRequest, DeploymentStatus, FieldType } from '@/lib/types';

export default function DeploymentsPage() {
  const [deployments, setDeployments] = useState<DeploymentRequest[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDeployments();
  }, []);

  const loadDeployments = async () => {
    setLoading(true);
    const result = await deploymentsApi.list();
    if (result.data) {
      setDeployments(Array.isArray(result.data) ? result.data : []);
    } else if (result.error) {
      setError(result.error);
    }
    setLoading(false);
  };

  const getStatusColor = (status: DeploymentStatus) => {
    switch (status) {
      case DeploymentStatus.PENDING:
        return 'bg-yellow-100 text-yellow-800';
      case DeploymentStatus.IN_PROGRESS:
        return 'bg-blue-100 text-blue-800';
      case DeploymentStatus.COMPLETED:
        return 'bg-green-100 text-green-800';
      case DeploymentStatus.CANCELLED:
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getFieldTypeColor = (type: FieldType) => {
    switch (type) {
      case FieldType.HIGH_ALTITUDE:
        return 'bg-purple-100 text-purple-800';
      case FieldType.ON_FIELD:
        return 'bg-orange-100 text-orange-800';
      case FieldType.PEACE:
        return 'bg-green-100 text-green-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Deployment Requests</h1>
              <p className="mt-2 text-gray-600">Manage and view deployment requests</p>
            </div>
            <div className="flex gap-3">
              <Link
                href="/"
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Back
              </Link>
              <Link
                href="/deployments/create"
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                Create Request
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading deployment requests...</p>
          </div>
        ) : error ? (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-red-800">{error}</p>
          </div>
        ) : deployments.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-lg shadow">
            <p className="text-gray-500">No deployment requests found. Create your first request to get started.</p>
          </div>
        ) : (
          <div className="grid gap-6">
            {deployments.map((deployment) => (
              <div key={deployment.id} className="bg-white shadow rounded-lg p-6 hover:shadow-md transition-shadow">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900">{deployment.request_name}</h3>
                    <p className="text-gray-600 mt-1">{deployment.location_name}</p>
                    <div className="flex gap-2 mt-3">
                      <span className={`px-2 py-1 text-xs font-semibold rounded ${getFieldTypeColor(deployment.field_type)}`}>
                        {deployment?.field_type?.replace(/_/g, ' ')}
                      </span>
                      <span className={`px-2 py-1 text-xs font-semibold rounded ${getStatusColor(deployment.status)}`}>
                        {deployment.status.replace(/_/g, ' ')}
                      </span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm text-gray-600">Min Experience: {deployment.min_experience_years} years</p>
                    {deployment.max_age && <p className="text-sm text-gray-600">Max Age: {deployment.max_age}</p>}
                    <Link
                      href={`/deployments/${deployment.id}/recommendations`}
                      className="mt-3 inline-block px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700"
                    >
                      View Recommendations
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
