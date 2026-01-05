
'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  deploymentsApi,
  weightConfigApi,
  FieldType,
  PhysicalRequirementLevel,
  UrgencyLevel,
  ArmyRank,
} from '@/lib/api';
import type { WeightConfig, WeightTemplate } from '@/lib/types';

// ==========================================
// TYPES AND INTERFACES
// ==========================================

type OperatorType = 'eq' | 'lt' | 'gt' | 'lte' | 'gte' | 'contains' | 'in' | 'between';
type OperatorTypeWithEmpty = OperatorType | '';

type ValueInputType = 'text' | 'number' | 'date' | 'dropdown' | 'multi-select' | 'importance';

interface FieldOption {
  id: string;
  label: string;
  valueInputType: ValueInputType;
  operators: { value: OperatorType; label: string }[];
  dropdownOptions?: { value: string; label: string }[];
  apiMapping: string; // Maps to the API field name
}

interface DynamicFormRule {
  id: string;
  field: string;
  operator: OperatorTypeWithEmpty;
  value: any;
  importance: number;
  comment: string;
}

// ==========================================
// FIELD DEFINITIONS
// ==========================================

const FIELD_OPTIONS: FieldOption[] = [
  {
    id: 'location_name',
    label: 'Location',
    valueInputType: 'text',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'contains', label: 'Contains' },
    ],
    apiMapping: 'location_name',
  },
  {
    id: 'field_type',
    label: 'Field Type',
    valueInputType: 'dropdown',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'in', label: 'In' },
    ],
    dropdownOptions: [
      { value: FieldType.HIGH_ALTITUDE, label: 'High Altitude' },
      { value: FieldType.ON_FIELD, label: 'On Field' },
      { value: FieldType.PEACE, label: 'Peace Area' },
    ],
    apiMapping: 'field_type',
  },
  {
    id: 'required_by',
    label: 'Required By Date',
    valueInputType: 'date',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'lt', label: '< (Before)' },
      { value: 'lte', label: '<= (On or Before)' },
      { value: 'gt', label: '> (After)' },
      { value: 'gte', label: '>= (On or After)' },
    ],
    apiMapping: 'required_by',
  },
  {
    id: 'min_experience_years',
    label: 'Min Experience (Years)',
    valueInputType: 'number',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'lt', label: '< (Less than)' },
      { value: 'lte', label: '<= (At most)' },
      { value: 'gt', label: '> (More than)' },
      { value: 'gte', label: '>= (At least)' },
    ],
    apiMapping: 'min_experience_years',
  },
  {
    id: 'max_age',
    label: 'Max Age',
    valueInputType: 'number',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'lt', label: '< (Less than)' },
      { value: 'lte', label: '<= (At most)' },
      { value: 'gt', label: '> (More than)' },
      { value: 'gte', label: '>= (At least)' },
    ],
    apiMapping: 'max_age',
  },
  {
    id: 'required_rank',
    label: 'Required Ranks',
    valueInputType: 'multi-select',
    operators: [
      { value: 'in', label: 'In' },
    ],
    dropdownOptions: Object.values(ArmyRank).map(rank => ({
      value: rank,
      label: rank.replace(/_/g, ' '),
    })),
    apiMapping: 'required_rank',
  },
  {
    id: 'physical_requirement_level',
    label: 'Physical Requirement',
    valueInputType: 'dropdown',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'in', label: 'In' },
    ],
    dropdownOptions: [
      { value: PhysicalRequirementLevel.LOW, label: 'Low' },
      { value: PhysicalRequirementLevel.MEDIUM, label: 'Medium' },
      { value: PhysicalRequirementLevel.HIGH, label: 'High' },
    ],
    apiMapping: 'physical_requirement_level',
  },
  {
    id: 'urgency_level',
    label: 'Urgency Level',
    valueInputType: 'dropdown',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'in', label: 'In' },
    ],
    dropdownOptions: [
      { value: UrgencyLevel.LOW, label: 'Low' },
      { value: UrgencyLevel.MEDIUM, label: 'Medium' },
      { value: UrgencyLevel.HIGH, label: 'High' },
      { value: UrgencyLevel.CRITICAL, label: 'Critical' },
    ],
    apiMapping: 'urgency_level',
  },
  {
    id: 'requested_by',
    label: 'Requested By',
    valueInputType: 'text',
    operators: [
      { value: 'eq', label: '=' },
      { value: 'contains', label: 'Contains' },
    ],
    apiMapping: 'requested_by',
  },
];

// ==========================================
// VALUE INPUT COMPONENTS
// ==========================================

interface ValueInputProps {
  inputType: ValueInputType;
  value: any;
  onChange: (value: any) => void;
  dropdownOptions?: { value: string; label: string }[];
}

function ValueInput({ inputType, value, onChange, dropdownOptions = [] }: ValueInputProps) {
  switch (inputType) {
    case 'text':
      return (
        <input
          type="text"
          value={value || ''}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => onChange(e.target.value)}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      );

    case 'number':
      return (
        <input
          type="number"
          value={value || ''}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => onChange(e.target.value ? parseInt(e.target.value) : '')}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      );

    case 'date':
      return (
        <input
          type="date"
          value={value || ''}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => onChange(e.target.value)}
          min={new Date().toISOString().split('T')[0]}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      );

    case 'dropdown':
      return (
        <select
          value={value || ''}
          onChange={(e: React.ChangeEvent<HTMLSelectElement>) => onChange(e.target.value)}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        >
          <option value="">Select...</option>
          {dropdownOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      );

    case 'multi-select':
      return (
        <div className="flex flex-wrap gap-1 max-w-xs">
          {dropdownOptions.map((option) => (
            <label
              key={option.value}
              className={`inline-flex items-center px-2 py-1 text-xs rounded cursor-pointer border transition-colors ${
                (value || []).includes(option.value)
                  ? 'bg-blue-100 border-blue-500 text-blue-700'
                  : 'bg-white border-gray-300 hover:bg-gray-50'
              }`}
            >
              <input
                type="checkbox"
                checked={(value || []).includes(option.value)}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                  const currentValues = value || [];
                  if (e.target.checked) {
                    onChange([...currentValues, option.value]);
                  } else {
                    onChange(currentValues.filter((v: string) => v !== option.value));
                  }
                }}
                className="sr-only"
              />
              {option.label}
            </label>
          ))}
        </div>
      );

    case 'importance':
      return (
        <div className="flex items-center gap-2">
          <input
            type="range"
            min="1"
            max="100"
            value={value || 50}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => onChange(parseInt(e.target.value))}
            className="w-24 h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
          />
          <span className="text-sm font-medium text-gray-700 w-8 text-center">{value || 50}</span>
        </div>
      );

    default:
      return null;
  }
}

// ==========================================
// DYNAMIC FORM ROW COMPONENT
// ==========================================

interface DynamicFormRowProps {
  rule: DynamicFormRule;
  fieldOptions: FieldOption[];
  onChange: (rule: DynamicFormRule) => void;
  onCancel: () => void;
  isEditing: boolean;
}

function DynamicFormRow({ rule, fieldOptions, onChange, onCancel, isEditing }: DynamicFormRowProps) {
  const selectedField = fieldOptions.find(f => f.id === rule.field);
  const operatorOptions = selectedField?.operators || [];

  return (
    <div className="grid grid-cols-12 gap-2 items-start p-3 bg-gray-50 rounded-lg">
      {/* Field Dropdown */}
      <div className="col-span-2">
        <label className="block text-xs font-medium text-gray-600 mb-1">Field</label>
        <select
          value={rule.field}
          onChange={(e) => onChange({ ...rule, field: e.target.value, value: '', operator: '' })}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        >
          <option value="">Select field...</option>
          {fieldOptions.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      {/* Operator Dropdown */}
      <div className="col-span-2">
        <label className="block text-xs font-medium text-gray-600 mb-1">Operator</label>
        <select
          value={rule.operator}
          onChange={(e) => onChange({ ...rule, operator: e.target.value as OperatorType })}
          disabled={!rule.field}
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:bg-gray-100 disabled:cursor-not-allowed"
        >
          <option value="">Select operator...</option>
          {operatorOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      {/* Value Input */}
      <div className="col-span-2">
        <label className="block text-xs font-medium text-gray-600 mb-1">Value</label>
        {selectedField ? (
          <ValueInput
            inputType={selectedField.valueInputType}
            value={rule.value}
            onChange={(value) => onChange({ ...rule, value })}
            dropdownOptions={selectedField.dropdownOptions}
          />
        ) : (
          <div className="w-full px-2 py-1.5 text-sm text-gray-400 border border-gray-300 rounded bg-gray-50">
            Select field first
          </div>
        )}
      </div>

      {/* Importance Slider */}
      <div className="col-span-2">
        <label className="block text-xs font-medium text-gray-600 mb-1">Importance</label>
        <ValueInput
          inputType="importance"
          value={rule.importance}
          onChange={(value) => onChange({ ...rule, importance: value })}
        />
      </div>

      {/* Comment */}
      <div className="col-span-2">
        <label className="block text-xs font-medium text-gray-600 mb-1">Comment</label>
        <input
          type="text"
          value={rule.comment}
          onChange={(e) => onChange({ ...rule, comment: e.target.value })}
          placeholder="Additional notes..."
          className="w-full px-2 py-1.5 text-sm border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>

      {/* Action Buttons */}
      <div className="col-span-2 flex items-end gap-2">
        <button
          type="button"
          onClick={onCancel}
          className="px-3 py-1.5 text-sm text-gray-600 border border-gray-300 rounded hover:bg-gray-100"
        >
          {isEditing ? 'Cancel' : 'Clear'}
        </button>
      </div>
    </div>
  );
}

// ==========================================
// SAVED RULE CARD COMPONENT
// ==========================================

interface SavedRuleCardProps {
  rule: DynamicFormRule;
  fieldOptions: FieldOption[];
  onEdit: () => void;
  onDelete: () => void;
}

function SavedRuleCard({ rule, fieldOptions, onEdit, onDelete }: SavedRuleCardProps) {
  const selectedField = fieldOptions.find(f => f.id === rule.field);
  const operatorLabel = selectedField?.operators.find(o => o.value === rule.operator)?.label || rule.operator;

  const formatValue = () => {
    if (selectedField?.valueInputType === 'multi-select') {
      return (rule.value || []).map((v: string) =>
        selectedField.dropdownOptions?.find(opt => opt.value === v)?.label || v
      ).join(', ');
    }
    if (selectedField?.dropdownOptions) {
      return selectedField.dropdownOptions.find(opt => opt.value === rule.value)?.label || rule.value;
    }
    return rule.value;
  };

  return (
    <div className="flex items-center justify-between p-3 bg-white border border-gray-200 rounded-lg hover:shadow-sm transition-shadow">
      <div className="flex-1 grid grid-cols-5 gap-4 text-sm">
        <div>
          <span className="font-medium text-gray-700">{selectedField?.label || rule.field}</span>
        </div>
        <div>
          <span className="text-gray-600">{operatorLabel}</span>
        </div>
        <div>
          <span className="text-gray-800">{formatValue()}</span>
        </div>
        <div>
          <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
            rule.importance >= 75 ? 'bg-red-100 text-red-700' :
            rule.importance >= 50 ? 'bg-yellow-100 text-yellow-700' :
            'bg-green-100 text-green-700'
          }`}>
            {rule.importance}% importance
          </span>
        </div>
        <div>
          <span className="text-gray-500 italic">{rule.comment || '-'}</span>
        </div>
      </div>
      <div className="flex gap-2 ml-4">
        <button
          type="button"
          onClick={onEdit}
          className="p-1.5 text-blue-600 hover:bg-blue-50 rounded"
          title="Edit"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
          </svg>
        </button>
        <button
          type="button"
          onClick={onDelete}
          className="p-1.5 text-red-600 hover:bg-red-50 rounded"
          title="Delete"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      </div>
    </div>
  );
}

// ==========================================
// WEIGHT SLIDER COMPONENT
// ==========================================

function WeightSlider({
  label,
  value,
  onChange,
  description,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  description: string;
}) {
  const percentage = Math.round(value * 100);

  return (
    <div>
      <div className="flex justify-between items-center mb-1">
        <label className="text-sm font-medium text-gray-700">{label}</label>
        <span className="text-sm text-gray-500">{percentage}%</span>
      </div>
      <input
        type="range"
        min="0"
        max="1"
        step="0.01"
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
      />
      <p className="text-xs text-gray-500 mt-1">{description}</p>
    </div>
  );
}

// ==========================================
// MAIN PAGE COMPONENT
// ==========================================

export default function CreateDeploymentPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [requestName, setRequestName] = useState<string>('');

  // Weight configuration state
  const [weightTemplates, setWeightTemplates] = useState<WeightTemplate[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState<string>('standard');
  const [customWeights, setCustomWeights] = useState<WeightConfig | null>(null);
  const [showCustomWeights, setShowCustomWeights] = useState(false);
  const [loadingWeights, setLoadingWeights] = useState(true);

  // Dynamic form state
  const [currentRule, setCurrentRule] = useState<DynamicFormRule>({
    id: '',
    field: '',
    operator: '' as OperatorType,
    value: '',
    importance: 50,
    comment: '',
  });
  const [savedRules, setSavedRules] = useState<DynamicFormRule[]>([]);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);

  // Load weight templates on mount
  useEffect(() => {
    const loadWeightTemplates = async () => {
      const result = await weightConfigApi.getTemplates();
      if (result.data) {
        setWeightTemplates(result.data);
      }
      setLoadingWeights(false);
    };
    loadWeightTemplates();
  }, []);

  // Field type presets for auto-fill
  const getFieldPresets = (fieldType: FieldType) => {
    const presets = {
      [FieldType.HIGH_ALTITUDE]: {
        physical_requirement_level: PhysicalRequirementLevel.HIGH,
        min_experience_years: 5,
        max_age: 45,
        recommended_template: 'high_altitude_priority',
      },
      [FieldType.ON_FIELD]: {
        physical_requirement_level: PhysicalRequirementLevel.MEDIUM,
        min_experience_years: 3,
        max_age: 52,
        recommended_template: 'standard',
      },
      [FieldType.PEACE]: {
        physical_requirement_level: PhysicalRequirementLevel.LOW,
        min_experience_years: 1,
        max_age: 60,
        recommended_template: 'standard',
      },
    };
    return presets[fieldType];
  };

  // Apply field type presets
  const applyFieldTypePreset = (fieldType: FieldType) => {
    const presets = getFieldPresets(fieldType);

    // Add/update rules based on presets
    const rulesToAdd: Partial<DynamicFormRule>[] = [
      { field: 'physical_requirement_level', operator: 'eq', value: presets.physical_requirement_level, importance: 0, comment: '' },
      { field: 'min_experience_years', operator: 'gte', value: presets.min_experience_years, importance: 0, comment: '' },
      { field: 'max_age', operator: 'lte', value: presets.max_age, importance: 0, comment: '' },
    ];

    // Remove existing rules for these fields
    const updatedRules = savedRules.filter(r => !['physical_requirement_level', 'min_experience_years', 'max_age'].includes(r.field));

    // Add new rules
    rulesToAdd.forEach((rule, index) => {
      updatedRules.push({
        id: `preset-${Date.now()}-${index}`,
        ...rule,
      } as DynamicFormRule);
    });

    setSavedRules(updatedRules);

    // Auto-select recommended weight template
    setSelectedTemplate(presets.recommended_template);
    const template = weightTemplates.find((t: WeightTemplate) => t.id === presets.recommended_template);
    if (template) {
      setCustomWeights(template.weights);
    }
  };

  // Handle weight template selection
  const handleTemplateChange = (e: Event) => {
    const target = e.target as HTMLSelectElement;
    const templateId = target.value;
    setSelectedTemplate(templateId);

    const template = weightTemplates.find((t: WeightTemplate) => t.id === templateId);
    if (template) {
      setCustomWeights({ ...template.weights });
    }
  };

  // Handle custom weight adjustment
  const handleWeightChange = (field: keyof WeightConfig, value: number) => {
    setCustomWeights(prev => prev ? { ...prev, [field]: value } : null);
  };

  // Toggle custom weights section
  const toggleCustomWeights = () => {
    if (!showCustomWeights && customWeights === null) {
      const template = weightTemplates.find((t: WeightTemplate) => t.id === selectedTemplate);
      if (template) {
        setCustomWeights({ ...template.weights });
      }
    }
    setShowCustomWeights(!showCustomWeights);
  };

  // Validate current rule
  const validateRule = (rule: DynamicFormRule): string | null => {
    if (!rule.field) return 'Please select a field';
    if (!rule.operator) return 'Please select an operator';
    if (!rule.value || (Array.isArray(rule.value) && rule.value.length === 0)) return 'Please enter a value';
    if (rule.importance < 1 || rule.importance > 100) return 'Importance must be between 1 and 100';
    return null;
  };

  // Handle Add button
  const handleAdd = () => {
    const validationError = validateRule(currentRule);
    if (validationError) {
      setValidationError(validationError);
      setTimeout(() => setValidationError(null), 3000);
      return;
    }

    // Check if field already exists in saved rules
    const existingIndex = savedRules.findIndex(r => r.field === currentRule.field);
    if (existingIndex !== -1) {
      setValidationError(`A rule for ${FIELD_OPTIONS.find(f => f.id === currentRule.field)?.label} already exists. Please edit or delete it first.`);
      setTimeout(() => setValidationError(null), 3000);
      return;
    }

    setSavedRules([...savedRules, { ...currentRule, id: `rule-${Date.now()}` }]);
    resetCurrentRule();
  };

  // Handle Edit
  const handleEdit = (index: number) => {
    setEditingIndex(index);
    setCurrentRule({ ...savedRules[index] });
  };

  // Handle Update (when editing)
  const handleUpdate = () => {
    const validationError = validateRule(currentRule);
    if (validationError) {
      setValidationError(validationError);
      setTimeout(() => setValidationError(null), 3000);
      return;
    }

    if (editingIndex !== null) {
      const updatedRules = [...savedRules];
      updatedRules[editingIndex] = { ...currentRule, id: savedRules[editingIndex].id };
      setSavedRules(updatedRules);
      setEditingIndex(null);
      resetCurrentRule();
    }
  };

  // Handle Delete
  const handleDelete = (index: number) => {
    setSavedRules(savedRules.filter((_, i) => i !== index));
    if (editingIndex === index) {
      setEditingIndex(null);
      resetCurrentRule();
    }
  };

  // Handle Cancel
  const handleCancel = () => {
    setEditingIndex(null);
    resetCurrentRule();
  };

  // Reset current rule
  const resetCurrentRule = () => {
    setCurrentRule({
      id: '',
      field: '',
      operator: '' as OperatorType,
      value: '',
      importance: 50,
      comment: '',
    });
  };

  // Convert saved rules to API request format
  const convertRulesToApiFormat = () => {
    const requestData: any = {
      required_courses: [],
    };

    savedRules.forEach((rule) => {
      const fieldOption = FIELD_OPTIONS.find(f => f.id === rule.field);
      if (!fieldOption) return;

      // For fields like required_rank that should accumulate values
      if (fieldOption.apiMapping === 'required_rank') {
        requestData[fieldOption.apiMapping] = rule.value;
      } else if (fieldOption.valueInputType === 'multi-select') {
        requestData[fieldOption.apiMapping] = rule.value;
      } else {
        requestData[fieldOption.apiMapping] = rule.value;
      }
    });

    return requestData;
  };

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    // Validate Request Name (only required field)
    if (!requestName || requestName.trim() === '') {
      setError('Request Name is required.');
      setLoading(false);
      return;
    }

    // All other fields are optional - LLM will handle partial or no criteria
    // If no rules are provided, all candidates will be scored equally (neutral score of 50)
    // If rules are provided, only those criteria will be considered for scoring

    // Optional: Validate that total importance equals 100 (only if rules exist)
    if (savedRules.length > 0) {
      const totalImportance = savedRules.reduce((sum: number, rule: DynamicFormRule) => sum + rule.importance, 0);
      if (totalImportance !== 100) {
        setError(`The total importance of all rules must equal 100%. Current total: ${totalImportance}%. Please adjust the importance values.`);
        setLoading(false);
        return;
      }
    }

    const requestData = convertRulesToApiFormat();
    requestData.request_name = requestName;
    requestData.weight_config = showCustomWeights ? customWeights : undefined;

    const result = await deploymentsApi.create(requestData);

    if (result.data) {
      router.push(`/deployments/${result.data.id}/recommendations`);
    } else {
      setError(result.error || 'Failed to create deployment request');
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
              href="/deployments"
              className="text-gray-600 hover:text-gray-800"
            >
              &larr; Back
            </Link>
            <h1 className="text-3xl font-bold text-gray-900">Create Deployment Request</h1>
          </div>
        </div>
      </div>

      {/* Form */}
      <div className="max-w-6xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <div className="bg-white shadow rounded-lg p-6">
          {error && (
            <div className="mb-4 bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-red-800">{error}</p>
            </div>
          )}

          {validationError && (
            <div className="mb-4 bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <p className="text-yellow-800">{validationError}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-8">
            {/* Request Name - Standalone Required Field */}
            <div>
              <label htmlFor="request_name" className="block text-sm font-medium text-gray-700">
                Request Name <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                id="request_name"
                name="request_name"
                value={requestName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRequestName(e.target.value)}
                required
                placeholder="e.g., Siachen Deployment - January 2025"
                className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">
                A descriptive name for this deployment request.
              </p>
            </div>

            {/* Dynamic Form Builder Section */}
            <div>
              <h2 className="text-lg font-semibold text-gray-900 mb-4">Deployment Criteria Builder</h2>
              <p className="text-sm text-gray-500 mb-4">
                Add rules to define your deployment requirements. Each rule specifies a field, operator, value, importance, and optional comment.
                <strong> The total importance of all rules must equal exactly 100%.</strong>
              </p>

              {/* Current Rule Row */}
              <div className="mb-4">
                <DynamicFormRow
                  rule={currentRule}
                  fieldOptions={FIELD_OPTIONS}
                  onChange={setCurrentRule}
                  onCancel={handleCancel}
                  isEditing={editingIndex !== null}
                />

                {/* Action Buttons */}
                <div className="flex justify-end gap-2 mt-3">
                  {editingIndex !== null ? (
                    <>
                      <button
                        type="button"
                        onClick={handleUpdate}
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium"
                      >
                        Update Rule
                      </button>
                      <button
                        type="button"
                        onClick={handleCancel}
                        className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 text-sm font-medium"
                      >
                        Cancel Edit
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={handleAdd}
                        className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm font-medium"
                      >
                        Add Rule
                      </button>
                    </>
                  )}
                </div>
              </div>

              {/* Saved Rules Section */}
              {savedRules.length > 0 && (
                <div className="mt-6">
                  <div className="flex items-center justify-between mb-3">
                    <h3 className="text-md font-semibold text-gray-800">
                      Saved Rules ({savedRules.length})
                    </h3>
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-gray-600">Total Importance:</span>
                      <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                        savedRules.reduce((sum: number, rule: DynamicFormRule) => sum + rule.importance, 0) === 100
                          ? 'bg-green-100 text-green-700'
                          : 'bg-red-100 text-red-700'
                      }`}>
                        {savedRules.reduce((sum: number, rule: DynamicFormRule) => sum + rule.importance, 0)}%
                      </span>
                    </div>
                  </div>
                  <div className="space-y-2 max-h-80 overflow-y-auto">
                    <div className="grid grid-cols-5 gap-4 px-3 py-2 bg-gray-100 rounded-lg text-xs font-medium text-gray-600">
                      <div>Field</div>
                      <div>Operator</div>
                      <div>Value</div>
                      <div>Importance</div>
                      <div>Comment</div>
                    </div>
                    {savedRules.map((rule, index) => (
                      <SavedRuleCard
                        key={rule.id}
                        rule={rule}
                        fieldOptions={FIELD_OPTIONS}
                        onEdit={() => handleEdit(index)}
                        onDelete={() => handleDelete(index)}
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Quick Presets */}
              <div className="mt-6 pt-6 border-t border-gray-200">
                <h3 className="text-md font-semibold text-gray-800 mb-3">Quick Presets</h3>
                <p className="text-sm text-gray-500 mb-3">
                  Auto-fill common deployment patterns
                </p>
                <div className="flex gap-2 flex-wrap">
                  {Object.values(FieldType).map((fieldType) => (
                    <button
                      key={fieldType}
                      type="button"
                      onClick={() => applyFieldTypePreset(fieldType as FieldType)}
                      className="px-3 py-1.5 text-sm border border-gray-300 rounded-lg hover:bg-gray-50"
                    >
                      {fieldType.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, l => l.toUpperCase())}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Buttons */}
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Link
                href="/deployments"
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Cancel
              </Link>
              <button
                type="submit"
                disabled={loading || savedRules.length === 0}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400"
              >
                {loading ? 'Creating...' : 'Create & Get Recommendations'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
