-- Optional school-reviewed migration for staff-assisted scan registration.
-- Apply in the CORE change lane only. Student self-service uses the existing self RPC.
BEGIN;
CREATE FUNCTION public.approval_lookup_student(p_student_no text)
RETURNS jsonb LANGUAGE sql STABLE SECURITY INVOKER SET search_path = ''
AS $$
 SELECT jsonb_build_object('core_student_id', s.id, 'student_no', s.student_no, 'name', s.name)
 FROM core.students s WHERE s.student_no=p_student_no AND s.is_active
$$;
REVOKE ALL ON FUNCTION public.approval_lookup_student(text) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.approval_lookup_student(text) TO service_role;
NOTIFY pgrst,'reload schema';
COMMIT;
