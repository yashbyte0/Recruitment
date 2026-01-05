/**
 * Add Candidate Page
 */
'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { candidatesApi, ArmyRank, CandidateStatus } from '@/lib/api';

export default function AddCandidatePage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const formData = new FormData(e.currentTarget);

    // Parse experience by field (optional fields)
    const getExperienceValue = (field: string): number => {
      const value = formData.get(`exp_${field}`);
      return value && value !== '' ? parseFloat(value as string) : 0;
    };

    const experience_by_field = {
      HIGH_ALTITUDE: getExperienceValue('HIGH_ALTITUDE'),
      ON_FIELD: getExperienceValue('ON_FIELD'),
      PEACE: getExperienceValue('PEACE'),
    };

    // Calculate total experience years from field experience
    const total_experience = experience_by_field.HIGH_ALTITUDE +
                            experience_by_field.ON_FIELD +
                            experience_by_field.PEACE;

    // Parse medical fitness status
    const medicalFitness = formData.get('medical_fitness') as string;
    const medicalNotes = formData.get('medical_notes') as string;
    const medical_fitness_status: Record<string, any> = {
      overall: medicalFitness || 'FIT',
    };
    if (medicalNotes && medicalNotes.trim()) {
      medical_fitness_status.notes = medicalNotes.trim();
    }

    // Parse date of birth
    const dateOfBirth = formData.get('date_of_birth') as string;

    const candidateData = {
      name: formData.get('name') as string,
      date_of_birth: dateOfBirth || undefined,
      rank: formData.get('rank') as ArmyRank,
      experience_years: total_experience,
      experience_by_field,
      current_status: formData.get('status') as CandidateStatus,
      medical_fitness_status,
      preferred_fields: [],
      medical_contraindications: [],
    };

    const result = await candidatesApi.create(candidateData);

    if (result.data) {
      router.push('/candidates');
    } else {
      setError(result.error || 'Failed to create candidate');
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex items-center gap-4">
            <Link
              href="/candidates"
              className="text-gray-600 hover:text-gray-800"
            >
              &larr; Back
            </Link>
            <h1 className="text-3xl font-bold text-gray-900">Add New Candidate</h1>
          </div>
        </div>
      </div>

      {/* Form */}
      <div className="max-w-3xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <div className="bg-white shadow rounded-lg p-6">
          {error && (
            <div className="mb-4 bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-red-800">{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Name */}
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-gray-700">
                Full Name <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                name="name"
                id="name"
                required
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
            </div>

            {/* Rank */}
            <div>
              <label htmlFor="rank" className="block text-sm font-medium text-gray-700">
                Rank <span className="text-red-500">*</span>
              </label>
              <select
                name="rank"
                id="rank"
                required
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                {Object.values(ArmyRank).map((rank) => (
                  <option key={rank} value={rank}>{rank.replace(/_/g, ' ')}</option>
                ))}
              </select>
            </div>

            {/* Date of Birth */}
            <div>
              <label htmlFor="date_of_birth" className="block text-sm font-medium text-gray-700">
                Date of Birth
              </label>
              <input
                type="date"
                name="date_of_birth"
                id="date_of_birth"
                max={new Date().toISOString().split('T')[0]}
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="mt-1 text-sm text-gray-500">Age will be calculated automatically from date of birth</p>
            </div>

            {/* Experience by Field */}
            <div className="border border-gray-200 rounded-lg p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-3">
                Experience by Field Type (Optional)
              </h3>
              <p className="text-xs text-gray-500 mb-3">
                Enter years of experience in each field. If not provided, it will be calculated as 0.
              </p>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label htmlFor="exp_HIGH_ALTITUDE" className="block text-sm font-medium text-gray-600">
                    High Altitude (Years)
                  </label>
                  <input
                    type="number"
                    name="exp_HIGH_ALTITUDE"
                    id="exp_HIGH_ALTITUDE"
                    min="0"
                    step="0.1"
                    placeholder="0"
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
                <div>
                  <label htmlFor="exp_ON_FIELD" className="block text-sm font-medium text-gray-600">
                    On Field (Years)
                  </label>
                  <input
                    type="number"
                    name="exp_ON_FIELD"
                    id="exp_ON_FIELD"
                    min="0"
                    step="0.1"
                    placeholder="0"
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
                <div>
                  <label htmlFor="exp_PEACE" className="block text-sm font-medium text-gray-600">
                    Peace (Years)
                  </label>
                  <input
                    type="number"
                    name="exp_PEACE"
                    id="exp_PEACE"
                    min="0"
                    step="0.1"
                    placeholder="0"
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
              </div>
            </div>

            {/* Medical Fitness Status */}
            <div className="border border-gray-200 rounded-lg p-4">
              <h3 className="text-sm font-medium text-gray-700 mb-3">
                Medical Fitness Status
              </h3>
              <div className="space-y-4">
                <div>
                  <label htmlFor="medical_fitness" className="block text-sm font-medium text-gray-600">
                    Overall Fitness
                  </label>
                  <select
                    name="medical_fitness"
                    id="medical_fitness"
                    defaultValue="FIT"
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  >
                    <option value="FIT">Fit</option>
                    <option value="MEDICAL_UNFIT">Medical Unfit</option>
                    <option value="TEMPORARILY_UNFIT">Temporarily Unfit</option>
                    <option value="PARTIALLY_FIT">Partially Fit</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="medical_notes" className="block text-sm font-medium text-gray-600">
                    Medical Notes (Optional)
                  </label>
                  <textarea
                    name="medical_notes"
                    id="medical_notes"
                    rows={3}
                    placeholder="Any additional medical information..."
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
              </div>
            </div>

            {/* Status */}
            <div>
              <label htmlFor="status" className="block text-sm font-medium text-gray-700">
                Current Status
              </label>
              <select
                name="status"
                id="status"
                defaultValue="AVAILABLE"
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              >
                {Object.values(CandidateStatus).map((status) => (
                  <option key={status} value={status}>{status.replace(/_/g, ' ')}</option>
                ))}
              </select>
            </div>

            {/* Buttons */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Link
                href="/candidates"
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Cancel
              </Link>
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400"
              >
                {loading ? 'Creating...' : 'Create Candidate'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
