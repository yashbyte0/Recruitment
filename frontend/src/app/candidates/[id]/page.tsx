/**
 * Candidate Details Page
 */
'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import Link from 'next/link';
import { candidatesApi, coursesApi, postingsApi, CandidateStatus, FieldType } from '@/lib/api';
import { Candidate, CourseCompletion, Posting, Course } from '@/lib/types';

export default function CandidateDetailsPage() {
  const router = useRouter();
  const params = useParams();
  const candidateId = params.id as string;

  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [courseCompletions, setCourseCompletions] = useState<CourseCompletion[]>([]);
  const [allCourses, setAllCourses] = useState<Course[]>([]);
  const [postings, setPostings] = useState<Posting[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAddCourse, setShowAddCourse] = useState(false);
  const [addCourseLoading, setAddCourseLoading] = useState(false);
  const [addCourseError, setAddCourseError] = useState<string | null>(null);

  useEffect(() => {
    loadData();
  }, [candidateId]);

  const loadData = async () => {
    setLoading(true);
    setError(null);

    // Load candidate details
    const candidateResult = await candidatesApi.get(candidateId);
    if (candidateResult.error) {
      setError(candidateResult.error);
      setLoading(false);
      return;
    }
    setCandidate(candidateResult.data as Candidate);

    // Load course completions
    const completionsResult = await coursesApi.getCandidateCompletions(candidateId);
    if (completionsResult.data) {
      setCourseCompletions(completionsResult.data as CourseCompletion[]);
    }

    // Load all courses for the dropdown
    const coursesResult = await coursesApi.list();
    if (coursesResult.data) {
      setAllCourses(coursesResult.data as Course[]);
    }

    // Load posting history
    const postingsResult = await postingsApi.list(candidateId);
    if (postingsResult.data) {
      setPostings(Array.isArray(postingsResult.data) ? postingsResult.data : []);
    }

    setLoading(false);
  };

  const handleAddCourse = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setAddCourseLoading(true);
    setAddCourseError(null);

    const formData = new FormData(e.currentTarget);
    const completionData = {
      course_id: formData.get('course_id') as string,
      completion_date: formData.get('completion_date') as string,
      grade_achieved: formData.get('grade_achieved') as string || undefined,
      completion_percentage: parseFloat(formData.get('completion_percentage') as string),
    };

    const result = await coursesApi.addCompletion(candidateId, completionData);
    if (result.error) {
      setAddCourseError(result.error);
      setAddCourseLoading(false);
    } else {
      setShowAddCourse(false);
      setAddCourseLoading(false);
      loadData(); // Reload to show new completion
    }
  };

  const handleDeleteCourse = async (completionId: string) => {
    if (!confirm('Are you sure you want to delete this course completion?')) return;

    const result = await coursesApi.deleteCompletion(candidateId, completionId);
    if (result.error) {
      setError(result.error);
    } else {
      loadData(); // Reload to update the list
    }
  };

  const handleDeleteCandidate = async () => {
    if (!confirm('Are you sure you want to delete this candidate? This action cannot be undone.')) return;

    const result = await candidatesApi.delete(candidateId);
    if (result.error) {
      setError(result.error);
    } else {
      router.push('/candidates');
    }
  };

  const handleRecalculate = async () => {
    const result = await candidatesApi.recalculate(candidateId);
    if (result.error) {
      setError(result.error);
    } else {
      loadData(); // Reload to show updated data
    }
  };

  const getStatusColor = (status: CandidateStatus) => {
    switch (status) {
      case CandidateStatus.AVAILABLE:
        return 'bg-green-100 text-green-800';
      case CandidateStatus.DEPLOYED:
        return 'bg-blue-100 text-blue-800';
      case CandidateStatus.ON_LEAVE:
        return 'bg-yellow-100 text-yellow-800';
      case CandidateStatus.MEDICAL:
        return 'bg-red-100 text-red-800';
      case CandidateStatus.RETIRED:
        return 'bg-gray-100 text-gray-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getCourseName = (courseId: string) => {
    const course = allCourses.find(c => c.course_id === courseId);
    return course?.course_name || courseId;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error && !candidate) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-red-800">{error}</p>
            <Link href="/candidates" className="mt-4 inline-block text-blue-600 hover:underline">
              Back to Candidates
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!candidate) return null;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-4">
              <Link
                href="/candidates"
                className="text-gray-600 hover:text-gray-800"
              >
                &larr; Back
              </Link>
              <div>
                <h1 className="text-3xl font-bold text-gray-900">{candidate.name}</h1>
                <p className="mt-1 text-gray-600">
                  {candidate.rank.replace(/_/g, ' ')} • Age: {candidate.age || 'N/A'}
                </p>
              </div>
            </div>
            <div className="flex gap-3">
              <button
                onClick={handleRecalculate}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Recalculate Data
              </button>
              <Link
                href={`/candidates/${candidateId}/edit`}
                className="px-4 py-2 border border-blue-600 text-blue-600 rounded-lg hover:bg-blue-50"
              >
                Edit
              </Link>
              <button
                onClick={handleDeleteCandidate}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8 space-y-6">
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-red-800">{error}</p>
          </div>
        )}

        {/* Personal Information */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Personal Information</h2>
          <dl className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Full Name</dt>
              <dd className="mt-1 text-sm text-gray-900">{candidate.name}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Rank</dt>
              <dd className="mt-1 text-sm text-gray-900">{candidate.rank.replace(/_/g, ' ')}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Age</dt>
              <dd className="mt-1 text-sm text-gray-900">{candidate.age || 'N/A'}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Date of Birth</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {candidate.date_of_birth ? new Date(candidate.date_of_birth).toLocaleDateString() : 'N/A'}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Status</dt>
              <dd className="mt-1">
                <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusColor(candidate.current_status)}`}>
                  {candidate.current_status.replace(/_/g, ' ')}
                </span>
              </dd>
            </div>
          </dl>
        </div>

        {/* Experience Information */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Experience Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h3 className="text-sm font-medium text-gray-500 mb-2">Total Experience</h3>
              <p className="text-2xl font-bold text-gray-900">{candidate.experience_years} years</p>
            </div>
            <div>
              <h3 className="text-sm font-medium text-gray-500 mb-2">Experience by Field</h3>
              <dl className="space-y-1">
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">High Altitude:</span>
                  <span className="text-sm font-medium text-gray-900">{candidate.experience_by_field?.HIGH_ALTITUDE || 0} years</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">On Field:</span>
                  <span className="text-sm font-medium text-gray-900">{candidate.experience_by_field?.ON_FIELD || 0} years</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-gray-600">Peace:</span>
                  <span className="text-sm font-medium text-gray-900">{candidate.experience_by_field?.PEACE || 0} years</span>
                </div>
              </dl>
            </div>
          </div>
        </div>

        {/* Medical Fitness */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Medical Fitness</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <dt className="text-sm font-medium text-gray-500">Overall Fitness</dt>
              <dd className="mt-1">
                <span className={`px-2 py-1 text-sm font-semibold rounded-full ${
                  candidate.medical_fitness_status?.overall === 'FIT' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                }`}>
                  {candidate.medical_fitness_status?.overall || 'N/A'}
                </span>
              </dd>
              {candidate.medical_fitness_status?.notes && (
                <>
                  <dt className="text-sm font-medium text-gray-500 mt-3">Notes</dt>
                  <dd className="mt-1 text-sm text-gray-900">{candidate.medical_fitness_status.notes}</dd>
                </>
              )}
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Medical Contraindications</dt>
              <dd className="mt-1 flex flex-wrap gap-2">
                {candidate.medical_contraindications.length > 0 ? (
                  candidate.medical_contraindications.map((field, idx) => (
                    <span key={idx} className="px-2 py-1 text-xs font-semibold bg-red-100 text-red-800 rounded-full">
                      {field.replace(/_/g, ' ')}
                    </span>
                  ))
                ) : (
                  <span className="text-sm text-gray-500">None</span>
                )}
              </dd>
            </div>
          </div>
        </div>

        {/* Course Completions */}
        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Course Completions</h2>
            <button
              onClick={() => setShowAddCourse(!showAddCourse)}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
            >
              {showAddCourse ? 'Cancel' : 'Add Course'}
            </button>
          </div>

          {showAddCourse && (
            <div className="mb-6 p-4 border border-gray-200 rounded-lg">
              <h3 className="text-sm font-medium text-gray-700 mb-3">Add Course Completion</h3>
              {addCourseError && (
                <div className="mb-3 bg-red-50 border border-red-200 rounded p-2">
                  <p className="text-sm text-red-800">{addCourseError}</p>
                </div>
              )}
              <form onSubmit={handleAddCourse} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label htmlFor="course_id" className="block text-sm font-medium text-gray-700">Course</label>
                    <select
                      name="course_id"
                      id="course_id"
                      required
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                    >
                      <option value="">Select a course</option>
                      {allCourses.filter(c => c.is_active).map(course => (
                        <option key={course.course_id} value={course.course_id}>{course.course_name}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="completion_date" className="block text-sm font-medium text-gray-700">Completion Date</label>
                    <input
                      type="date"
                      name="completion_date"
                      id="completion_date"
                      required
                      max={new Date().toISOString().split('T')[0]}
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label htmlFor="grade_achieved" className="block text-sm font-medium text-gray-700">Grade (Optional)</label>
                    <input
                      type="text"
                      name="grade_achieved"
                      id="grade_achieved"
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label htmlFor="completion_percentage" className="block text-sm font-medium text-gray-700">Completion %</label>
                    <input
                      type="number"
                      name="completion_percentage"
                      id="completion_percentage"
                      min="0"
                      max="100"
                      step="0.1"
                      required
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
                    />
                  </div>
                </div>
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={addCourseLoading}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400"
                  >
                    {addCourseLoading ? 'Adding...' : 'Add Completion'}
                  </button>
                </div>
              </form>
            </div>
          )}

          {courseCompletions.length === 0 ? (
            <p className="text-sm text-gray-500">No course completions recorded.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Course</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Grade</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">%</th>
                    <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {courseCompletions.map(completion => (
                    <tr key={completion.id}>
                      <td className="px-4 py-3 text-sm text-gray-900">{getCourseName(completion.course_id)}</td>
                      <td className="px-4 py-3 text-sm text-gray-900">
                        {new Date(completion.completion_date).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-900">{completion.grade_achieved || '-'}</td>
                      <td className="px-4 py-3 text-sm text-gray-900">{completion.completion_percentage}%</td>
                      <td className="px-4 py-3 text-right text-sm">
                        <button
                          onClick={() => handleDeleteCourse(completion.id)}
                          className="text-red-600 hover:text-red-800"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Posting History */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Posting History</h2>
          {postings.length === 0 ? (
            <p className="text-sm text-gray-500">No posting history available.</p>
          ) : (
            <div className="space-y-3">
              {postings.map(posting => (
                <div key={posting.id} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="text-sm font-medium text-gray-900">{posting.location_name}</h3>
                      <p className="text-sm text-gray-600">
                        <span className={`px-2 py-0.5 text-xs font-semibold rounded-full ${
                          posting.field_type === FieldType.HIGH_ALTITUDE ? 'bg-purple-100 text-purple-800' :
                          posting.field_type === FieldType.ON_FIELD ? 'bg-green-100 text-green-800' :
                          'bg-blue-100 text-blue-800'
                        }`}>
                          {posting.field_type.replace(/_/g, ' ')}
                        </span>
                      </p>
                    </div>
                    {posting.is_active && (
                      <span className="px-2 py-1 text-xs font-semibold bg-blue-100 text-blue-800 rounded-full">
                        Active
                      </span>
                    )}
                  </div>
                  <div className="mt-2 text-sm text-gray-600">
                    <p>From: {new Date(posting.start_date).toLocaleDateString()}</p>
                    {posting.end_date && (
                      <p>To: {new Date(posting.end_date).toLocaleDateString()}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Metadata */}
        <div className="bg-gray-50 rounded-lg p-4">
          <div className="flex gap-6 text-xs text-gray-500">
            <span>Created: {new Date(candidate.created_at).toLocaleString()}</span>
            <span>Updated: {new Date(candidate.updated_at).toLocaleString()}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
