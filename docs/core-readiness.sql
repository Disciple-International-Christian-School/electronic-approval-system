-- Read-only preflight for the CORE operator. No RPC calls or student rows.
-- Run on the intended school project. Every column should be true.
WITH rpc AS (
    SELECT to_regprocedure('public.sat_my_student()') AS self_id,
           to_regprocedure('public.approval_lookup_student(text)') AS lookup_id
)
SELECT
    self_id IS NOT NULL AS self_installed,
    COALESCE(has_function_privilege('authenticated', self_id, 'EXECUTE')
             AND NOT has_function_privilege('anon', self_id, 'EXECUTE'), false) AS self_access_ok,
    lookup_id IS NOT NULL AS lookup_installed,
    COALESCE(p.proargnames[1] = 'p_student_no'
             AND p.prorettype = 'jsonb'::regtype AND NOT p.proretset
             AND NOT p.prosecdef, false) AS lookup_contract_ok,
    COALESCE(has_function_privilege('service_role', lookup_id, 'EXECUTE')
             AND NOT has_function_privilege('anon', lookup_id, 'EXECUTE')
             AND NOT has_function_privilege('authenticated', lookup_id, 'EXECUTE'),
             false) AS lookup_access_ok
FROM rpc LEFT JOIN pg_proc AS p ON p.oid = lookup_id;
