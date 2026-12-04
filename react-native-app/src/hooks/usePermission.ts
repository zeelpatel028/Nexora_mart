import { useAuth } from '../navigation/context/AuthContext';
import { PermissionAction, PermissionModule } from '../api/types';

export function usePermission(module?: PermissionModule) {
  const { isOwner, isEmployee, permissions, hasPermission } = useAuth();

  return {
    isOwner,
    isEmployee,
    permissions,
    hasPermission,
    canView: module ? hasPermission(module, 'view') : isOwner,
    canAdd: module ? hasPermission(module, 'add') : isOwner,
    canUpdate: module ? hasPermission(module, 'update') : isOwner,
    canDelete: module ? hasPermission(module, 'delete') : isOwner,
    can: (mod: PermissionModule, act: PermissionAction = 'view') => hasPermission(mod, act),
  };
}

export default usePermission;
