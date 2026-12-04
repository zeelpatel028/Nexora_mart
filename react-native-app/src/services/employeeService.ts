import apiClient from '../api/apiClient';
import Endpoints from '../api/endpoints';
import {
  Employee,
  EmployeeCredentialsResponse,
  EmployeeLeave,
  EmployeePermissionsMap,
  EmployeePortalDashboard,
  EmployeeSalary,
  EmployeeSummary,
} from '../api/types';

export interface EmployeeListResponse {
  items: Employee[];
  total: number;
  page: number;
  limit: number;
  summary: EmployeeSummary;
}

export interface SalaryListResponse {
  items: EmployeeSalary[];
  total: number;
  page: number;
  limit: number;
  summary?: {
    total_amount: number;
    paid_total: number;
    unpaid_total: number;
    paid_count: number;
    unpaid_count: number;
  };
}

export interface LeaveListResponse {
  items: EmployeeLeave[];
  total: number;
  page: number;
  limit: number;
  summary?: {
    pending: number;
    approved: number;
    rejected: number;
  };
}

export const employeeService = {
  async listEmployees(params?: {
    search?: string;
    status?: 'all' | 'active' | 'inactive';
    role?: string;
    page?: number;
    limit?: number;
  }): Promise<EmployeeListResponse> {
    return apiClient.get<EmployeeListResponse>(Endpoints.EMPLOYEES.LIST, { params });
  },

  async createEmployee(payload: {
    name: string;
    phone: string;
    email?: string;
    address?: string;
    role: string;
    salary: number;
    joining_date?: string;
    notes?: string;
    is_active?: boolean;
    generate_credentials?: boolean;
    password?: string;
    permissions?: EmployeePermissionsMap;
  }): Promise<Employee & { credentials?: EmployeeCredentialsResponse }> {
    return apiClient.post(Endpoints.EMPLOYEES.CREATE, payload);
  },

  async getEmployeeDetail(id: number): Promise<Employee> {
    return apiClient.get<Employee>(Endpoints.EMPLOYEES.DETAIL(id));
  },

  async updateEmployee(
    id: number,
    payload: Partial<{
      name: string;
      phone: string;
      email: string;
      address: string;
      role: string;
      salary: number;
      joining_date: string;
      notes: string;
      is_active: boolean;
    }>
  ): Promise<Employee> {
    return apiClient.put<Employee>(Endpoints.EMPLOYEES.UPDATE(id), payload);
  },

  async toggleStatus(id: number, is_active: boolean): Promise<Employee> {
    return apiClient.patch<Employee>(Endpoints.EMPLOYEES.STATUS(id), { is_active });
  },

  async deleteEmployee(id: number): Promise<{ success: boolean; message: string }> {
    return apiClient.delete(Endpoints.EMPLOYEES.DELETE(id));
  },

  async generateCredentials(
    id: number,
    payload?: { email?: string; password?: string }
  ): Promise<EmployeeCredentialsResponse> {
    return apiClient.post<EmployeeCredentialsResponse>(
      Endpoints.EMPLOYEES.CREDENTIALS(id),
      payload || {}
    );
  },

  async updatePermissions(
    id: number,
    permissions: EmployeePermissionsMap
  ): Promise<{ employee_id: number; permissions: EmployeePermissionsMap }> {
    return apiClient.put(Endpoints.EMPLOYEES.PERMISSIONS(id), { permissions });
  },

  async listAllSalaries(params?: {
    month?: string;
    status?: 'all' | 'paid' | 'unpaid';
    employee_id?: number;
    page?: number;
    limit?: number;
  }): Promise<SalaryListResponse> {
    return apiClient.get<SalaryListResponse>(Endpoints.EMPLOYEES.SALARIES_ALL, { params });
  },

  async recordSalary(
    employeeId: number,
    payload: {
      salary_month: string;
      base_salary?: number;
      bonus?: number;
      deductions?: number;
      status: 'paid' | 'unpaid';
      payment_date?: string;
      payment_method?: string;
      notes?: string;
    }
  ): Promise<EmployeeSalary> {
    return apiClient.post<EmployeeSalary>(
      Endpoints.EMPLOYEES.EMPLOYEE_SALARIES(employeeId),
      payload
    );
  },

  async paySalary(
    salaryId: number,
    payload: {
      status: 'paid' | 'unpaid';
      payment_date?: string;
      payment_method?: string;
      bonus?: number;
      deductions?: number;
      notes?: string;
    }
  ): Promise<EmployeeSalary> {
    return apiClient.patch<EmployeeSalary>(Endpoints.EMPLOYEES.SALARY_PAY(salaryId), payload);
  },

  async listAllLeaves(params?: {
    status?: 'all' | 'pending' | 'approved' | 'rejected';
    employee_id?: number;
    page?: number;
    limit?: number;
  }): Promise<LeaveListResponse> {
    return apiClient.get<LeaveListResponse>(Endpoints.EMPLOYEES.LEAVES_ALL, { params });
  },

  async reviewLeave(
    leaveId: number,
    payload: { status: 'approved' | 'rejected'; owner_remark?: string }
  ): Promise<EmployeeLeave> {
    return apiClient.patch<EmployeeLeave>(Endpoints.EMPLOYEES.LEAVE_REVIEW(leaveId), payload);
  },

  // Employee Self-Service Portal
  async getPortalDashboard(): Promise<EmployeePortalDashboard> {
    return apiClient.get<EmployeePortalDashboard>(Endpoints.EMPLOYEE_PORTAL.DASHBOARD);
  },

  async getMySalaries(params?: { page?: number; limit?: number }): Promise<SalaryListResponse> {
    return apiClient.get<SalaryListResponse>(Endpoints.EMPLOYEE_PORTAL.SALARIES, { params });
  },

  async getMyLeaves(params?: { page?: number; limit?: number }): Promise<LeaveListResponse> {
    return apiClient.get<LeaveListResponse>(Endpoints.EMPLOYEE_PORTAL.LEAVES, { params });
  },

  async requestLeave(payload: {
    leave_type: string;
    start_date: string;
    end_date: string;
    reason: string;
  }): Promise<EmployeeLeave> {
    return apiClient.post<EmployeeLeave>(Endpoints.EMPLOYEE_PORTAL.REQUEST_LEAVE, payload);
  },
};

export default employeeService;
