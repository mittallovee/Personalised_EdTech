// Generated from api/openapi.json by `pnpm --filter @qbank/api-client generate`. Do not edit.

export interface paths {
    "/health/live": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Process is running */
        get: operations["live_health_live_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health/ready": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Ready to serve: database reachable and schema up to date */
        get: operations["ready_health_ready_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Sign in with email and password */
        post: operations["login_api_v1_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/links/redeem": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Activate an account or reset its password with a one-time link
         * @description For people who are not signed in (no session or CSRF token needed): the token from the link and a new password. On success the person is signed in, exactly as after `POST /auth/login`. A reset ends all their other sessions. Rate-limited like sign-in.
         */
        post: operations["redeem_link_api_v1_auth_links_redeem_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Sign out */
        post: operations["logout_api_v1_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The signed-in user */
        get: operations["me_api_v1_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/methods": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Which sign-in methods are on
         * @description For the sign-in page: hides the Google button while Google is not set up.
         */
        get: operations["auth_methods_api_v1_auth_methods_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/google/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start signing in with Google
         * @description Returns the Google address to send the browser to, and sets a short-lived HttpOnly cookie that only this browser can finish the flow with. Nothing is created: signing in works only for a Google account somebody already linked.
         */
        post: operations["start_google_api_v1_auth_google_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/google/start-activation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start activating an account with Google
         * @description Like `POST /auth/google/start`, for a person who has an activation link and would rather use Google than set a password. The link is checked before leaving for Google, and again when Google calls back; the Google account is then bound to the person the link was made for. Nothing else is ever created.
         */
        post: operations["start_google_activation_api_v1_auth_google_start_activation_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/google/start-link": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start linking a Google account to my account
         * @description For a signed-in person with a password. The current password must be in this very request: a session alone is never enough. Wrong passwords count towards the sign-in lockout. Returns the Google address to send the browser to; when Google calls back, the account is linked (the session stays as it is). Only one Google account can be linked.
         */
        post: operations["start_google_link_api_v1_auth_google_start_link_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/google/unlink": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Unlink my Google account */
        post: operations["unlink_google_api_v1_auth_google_unlink_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/login-methods": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * How I can sign in
         * @description Whether the signed-in account has a password and a linked Google account.
         */
        get: operations["my_login_methods_api_v1_me_login_methods_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/google/callback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Where Google sends the browser back
         * @description Not called by our web app. On success the browser is redirected to the home page with a new session, as after `POST /auth/login`; for linking, to `/profile?google=linked`. Every failure (an unknown or replayed flow, a Google account nobody linked or already linked, no access any more, Google refusing) is the same redirect, to `/login?google=failed` (to `/profile?google=failed` when linking, to `/activate?google=failed` when activating), so nothing is revealed.
         */
        get: operations["google_callback_api_v1_auth_google_callback_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/2fa": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Where this platform admin stands with the second factor
         * @description Usable while the second factor is still pending: it is how a platform admin finishes signing in.
         */
        get: operations["get_status_api_v1_auth_2fa_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/2fa/enrol": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start setting up an authenticator app
         * @description Usable while the second factor is still pending: it is how a platform admin finishes signing in. Makes a new secret (calling it again before the first code is confirmed starts over) and returns it as text and as a QR code. Nothing is switched on until `/confirm` receives a right code.
         */
        post: operations["enrol_api_v1_auth_2fa_enrol_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/2fa/confirm": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Switch the second factor on with the first code
         * @description Usable while the second factor is still pending: it is how a platform admin finishes signing in. A right code switches it on, marks this session verified and returns the 10 recovery codes, **this one time only**. Wrong codes are counted; five in a row lock the check for 15 minutes.
         */
        post: operations["confirm_api_v1_auth_2fa_confirm_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/2fa/verify": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Finish signing in with a code or a recovery code
         * @description Usable while the second factor is still pending: it is how a platform admin finishes signing in. Send `code` (the 6 digits) or `recovery_code` (each works once, also while the 6-digit check is locked). Five wrong 6-digit codes in a row lock that check for 15 minutes.
         */
        post: operations["verify_api_v1_auth_2fa_verify_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/auth/2fa/recovery-codes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Make a new set of recovery codes
         * @description Replaces all the old codes, used or not, with 10 new ones, shown **this one time only**. Needs a session that has passed the second factor.
         */
        post: operations["new_recovery_codes_api_v1_auth_2fa_recovery_codes_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/audit-events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Audit log: who changed what, and when (I-03)
         * @description Owner and admins see their coaching's events. A platform admin sees the coaching they act in, or platform-level events when not acting in one. Newest first.
         */
        get: operations["list_audit_events_api_v1_audit_events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/organizations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** All coachings, newest first */
        get: operations["list_organizations_api_v1_platform_organizations_get"];
        put?: never;
        /**
         * Create a coaching and invite its first Owner (A-04)
         * @description Creates the coaching, the Owner's account (invited: it cannot sign in yet) and a one-time activation link valid for 24 hours. Send an `Idempotency-Key` so a retry after a lost response returns the same coaching (with a fresh link) instead of failing.
         */
        post: operations["create_organization_api_v1_platform_organizations_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/organizations/{organization_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One coaching */
        get: operations["get_organization_api_v1_platform_organizations__organization_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Rename a coaching or change its time zone
         * @description Send the ETag from your last read in `If-Match`. Only the fields sent change.
         */
        patch: operations["update_organization_api_v1_platform_organizations__organization_id__patch"];
        trace?: never;
    };
    "/api/v1/platform/organizations/{organization_id}/suspend": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Suspend a coaching (A-07)
         * @description Ends its members' sign-in sessions; they cannot sign in until it is reactivated, and its data is kept. Send the ETag in `If-Match`. Suspending a suspended coaching changes nothing.
         */
        post: operations["suspend_organization_api_v1_platform_organizations__organization_id__suspend_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/organizations/{organization_id}/reactivate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Reactivate a suspended coaching
         * @description Members sign in again. Send the ETag in `If-Match`.
         */
        post: operations["reactivate_organization_api_v1_platform_organizations__organization_id__reactivate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/acting-organization": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Act inside a coaching (A-06)
         * @description Until stopped or signed out, this sign-in session works inside that coaching with full authority. Changes are audited as made by a platform admin, and starting and stopping appear in the coaching's audit log. `/me` shows the coaching acted in.
         */
        post: operations["start_acting_api_v1_platform_acting_organization_post"];
        /** Stop acting inside a coaching */
        delete: operations["stop_acting_api_v1_platform_acting_organization_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Members of your coaching, newest first
         * @description Owner and admins (and a platform admin acting in the coaching). Removed members are left out.
         */
        get: operations["list_members_api_v1_members_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One member
         * @description The ETag is the member's revision, for changes that need `If-Match`.
         */
        get: operations["get_member_api_v1_members__membership_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/invitations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Invite an admin or faculty member (B-05)
         * @description Creates their account (invited: it cannot sign in yet) and a one-time activation link valid for 24 hours, for you to send them. Admins invite faculty; only the Owner invites admins. Send an `Idempotency-Key` so a retry after a lost response returns the same member (with a fresh link) instead of failing.
         */
        post: operations["invite_member_api_v1_members_invitations_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}/activation-link": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * New activation link for someone who has not activated yet
         * @description Valid for 24 hours; their earlier activation link stops working.
         */
        post: operations["new_activation_link_api_v1_members__membership_id__activation_link_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}/reset-link": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Password-reset link for an active account
         * @description Valid for 1 hour; using it sets a new password and signs the person out everywhere else. Admins make links for faculty, the Owner for admins too; the Owner's own link comes from a platform admin.
         */
        post: operations["new_reset_link_api_v1_members__membership_id__reset_link_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}/grants": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set a faculty member's grants (B-09)
         * @description Replaces their grants with the list sent (QC, APPROVE, PUBLISH, EDIT_OTHERS, MANAGE_AI_PROMPTS). Owner and admins may do this. Send the ETag from your last read in `If-Match`. The change applies from the member's next request.
         */
        put: operations["set_grants_api_v1_members__membership_id__grants_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}/change-role": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Promote faculty to admin, or demote an admin to faculty (B-08)
         * @description Owner only. Name the role you saw in `expected_role` and send the ETag from your last read in `If-Match`; if either is out of date nothing changes. Their grants are cleared (admins hold every grant anyway). The new role applies from their next request. The Owner changes only by a transfer of ownership.
         */
        post: operations["change_role_api_v1_members__membership_id__change_role_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/members/{membership_id}/remove": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Remove someone from the coaching (B-08, B-09, B-10)
         * @description Owner and admins remove faculty; only the Owner removes admins. Their sign-in sessions and unused links end at once; their content and history stay with the coaching. If they never activated, their email is freed. Name the role you saw in `expected_role` and send the ETag in `If-Match`. The Owner can't be removed.
         */
        post: operations["remove_member_api_v1_members__membership_id__remove_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/organization/transfer-ownership": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Hand the coaching to another admin (B-08)
         * @description The Owner (or a platform admin acting in the coaching) makes an admin of this coaching the Owner; the old Owner becomes an admin. Name the Owner you saw in `expected_owner_membership_id` and send that Owner's ETag (from `GET /members/{id}`) in `If-Match`; if either is out of date nothing changes. The new Owner must be an admin who has activated their account. The change applies from each person's next request.
         */
        post: operations["transfer_ownership_api_v1_organization_transfer_ownership_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/languages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The question languages
         * @description The same for every coaching. English comes first. Like the syllabus, they are for people in a coaching (or a platform admin acting in one).
         */
        get: operations["list_languages_api_v1_languages_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/catalogues/bloom": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The Bloom levels, easiest first */
        get: operations["list_bloom_levels_api_v1_catalogues_bloom_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/catalogues/difficulty-guide": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What each difficulty level from 1 to 10 means
         * @description Shown beside the difficulty field of the question editor.
         */
        get: operations["difficulty_guide_api_v1_catalogues_difficulty_guide_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/nodes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Syllabus items, in the admin's order
         * @description Everyone in the coaching can read them. Filter by `kind` and by `parent_id` (the items directly under one item). Retired items are included unless you ask for `state=ACTIVE`, which is what a picker for a new question should do.
         */
        get: operations["list_nodes_api_v1_taxonomy_nodes_get"];
        put?: never;
        /**
         * Add a syllabus item
         * @description Owner and admins. A subject goes under a class, a chapter under a subject, a topic under a chapter and a subtopic under a topic; a class has no parent. Send an `Idempotency-Key` so a retry after a lost response returns the same item instead of failing.
         */
        post: operations["create_node_api_v1_taxonomy_nodes_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/nodes/{node_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One syllabus item
         * @description The ETag is its revision, for changes that need `If-Match`.
         */
        get: operations["get_node_api_v1_taxonomy_nodes__node_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Rename, reorder or translate a syllabus item
         * @description Send the ETag you last read in `If-Match`. The kind and parent never change.
         */
        patch: operations["update_node_api_v1_taxonomy_nodes__node_id__patch"];
        trace?: never;
    };
    "/api/v1/taxonomy/nodes/{node_id}/deprecate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Retire a syllabus item
         * @description It can no longer be chosen for new questions; questions that already use it keep it. Items under it are not changed.
         */
        post: operations["deprecate_node_api_v1_taxonomy_nodes__node_id__deprecate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/nodes/{node_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Bring a retired syllabus item back */
        post: operations["restore_node_api_v1_taxonomy_nodes__node_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/assets/images": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Upload a picture
         * @description Any member of the coaching. Send the picture itself as the request body: PNG, JPEG or WebP, up to 10 MB and 40 megapixels. The server decides what the file is from its bytes (not its name or `Content-Type`), decodes it and stores a **re-encoded** copy, so location and camera data and anything else hidden in the file are gone; the width and height in the answer are those of the stored copy. SVG, GIF, HEIC, animated and unreadable files are refused (`IMAGE_INVALID`). Cropping is done in the browser first. Reading a picture is heavy work, so a user may upload only a limited number in a short time and the server decodes only a few at once: beyond that the answer is `429` (`RATE_LIMITED`) with a `Retry-After` header.
         */
        post: operations["upload_image_api_v1_assets_images_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/assets/{asset_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** What is known about one picture */
        get: operations["read_asset_api_v1_assets__asset_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/assets/{asset_id}/content": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The picture itself
         * @description Any member of the coaching; another coaching's picture answers 404. The `Content-Type` comes from our own record. The browser may keep the picture but must ask again each time (`Cache-Control: private, no-cache`), so a person who signs in on the same browser is checked afresh; if it has not changed (`If-None-Match`) the answer is `304`.
         */
        get: operations["read_content_api_v1_assets__asset_id__content_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Concepts, in name order
         * @description Filter by `subject_id` and `state` (use `state=ACTIVE` for a picker for a new question). `q` finds concepts whose name or an alias contains the text, in any case or spacing.
         */
        get: operations["list_concepts_api_v1_taxonomy_concepts_get"];
        put?: never;
        /**
         * Add a concept
         * @description Owner and admins. A concept belongs under a subject and never changes subject. Its name and aliases must differ from every other name and alias in the subject. Send an `Idempotency-Key` so a retry after a lost response returns the same concept.
         */
        post: operations["create_concept_api_v1_taxonomy_concepts_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One concept
         * @description The ETag is its revision, for changes that need `If-Match`.
         */
        get: operations["get_concept_api_v1_taxonomy_concepts__concept_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Rename a concept, or change its other-language names or aliases
         * @description Send the ETag you last read in `If-Match`. The subject never changes.
         */
        patch: operations["update_concept_api_v1_taxonomy_concepts__concept_id__patch"];
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}/deprecate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Retire a concept
         * @description It can no longer be chosen for new questions; questions that use it keep it.
         */
        post: operations["deprecate_concept_api_v1_taxonomy_concepts__concept_id__deprecate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Bring a retired concept back */
        post: operations["restore_concept_api_v1_taxonomy_concepts__concept_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}/links": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What a concept needs first and what needs it (approved links)
         * @description `depth=1` gives the direct links; `depth=2` also the links of those concepts, for the neighbourhood picture. Proposed and rejected links are not shown here.
         */
        get: operations["concept_links_api_v1_taxonomy_concepts__concept_id__links_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-links": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Concept links, oldest first (the review list)
         * @description Owner and admins. Filter by `state` (`PROPOSED` for the review list), by `subject_id` (either end is in that subject) or by `concept_id` (either end is that concept).
         */
        get: operations["list_links_api_v1_taxonomy_concept_links_get"];
        put?: never;
        /**
         * Link two concepts by hand
         * @description Owner and admins. The link is approved at once if the rules allow: both concepts active and of the same subject, no loop. A pair that was proposed or rejected before is approved (re-opened). Send an `Idempotency-Key` so a retry returns the same link.
         */
        post: operations["add_link_api_v1_taxonomy_concept_links_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-links/{link_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Approve a proposed (or rejected) link
         * @description Send the ETag you last read in `If-Match`. Asking for the state it has does nothing.
         */
        post: operations["approve_link_api_v1_taxonomy_concept_links__link_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-links/{link_id}/reject": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Reject a proposed link, or remove an approved one
         * @description Links are never deleted: a rejected link stays, so the AI does not propose it again. It can be approved again by hand.
         */
        post: operations["reject_link_api_v1_taxonomy_concept_links__link_id__reject_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}/merge-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * What merging this concept into another would do (changes nothing)
         * @description Owner and admins. Runs the merge and undoes it, so it also refuses what the merge would refuse: a loop among prerequisite links, for example.
         */
        post: operations["preview_merge_api_v1_taxonomy_concepts__concept_id__merge_preview_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concepts/{concept_id}/merge": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Merge this concept into another
         * @description Owner and admins; send the ETag of the concept being merged in `If-Match`. The concept stays (`merged_into_id` set); its name and aliases become aliases of the target, its links move, and saved question versions are not changed. There is no undo button: see the M10 demo notes.
         */
        post: operations["merge_concept_api_v1_taxonomy_concepts__concept_id__merge_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-link-runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The latest runs of Suggest links */
        get: operations["list_runs_api_v1_taxonomy_concept_link_runs_get"];
        put?: never;
        /**
         * Suggest prerequisite links for a subject with AI (or ask what it would cost)
         * @description Owner and admins, who may use AI. With `dry_run: true` the answer (200) is the number of concepts and batches and the most it could cost, and nothing starts. Otherwise the run starts in the background (202), is charged to your AI budget, and its proposals wait for review: nothing proposed is used until an admin approves it. Send an `Idempotency-Key` so a retry does not start a second run.
         */
        post: operations["start_run_api_v1_taxonomy_concept_link_runs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-link-runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One run of Suggest links */
        get: operations["get_run_api_v1_taxonomy_concept_link_runs__run_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/concept-link-runs/{run_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop a running run
         * @description The batch being asked finishes; the others are not started. What was proposed stays for review.
         */
        post: operations["cancel_run_api_v1_taxonomy_concept_link_runs__run_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/import-template": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * A CSV file to start an import from
         * @description One row per syllabus item or concept. Open it in Excel or any spreadsheet, fill it in, and upload it (as CSV or saved as .xlsx). Parts of a path are separated by `>`; a name that contains `>` is written with a backslash before it (`v \> u`).
         */
        get: operations["import_template_api_v1_taxonomy_import_template_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/imports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Upload a syllabus file and see what it would do
         * @description Owner and admins. Send the file itself as the request body (`.xlsx` or UTF-8 `.csv`, up to 5 MB and 20,000 rows) and its name in `file_name`. **Nothing in the syllabus changes**: the result lists every row as new, changed, unchanged or an error, with the reason for each error. A file that cannot be read at all is refused (`IMPORT_INVALID`). Send an `Idempotency-Key` so a retry returns the same preview. Reading a file is heavy work, so a user may upload only a few files in a short time and the server reads only a few files at once: beyond that the answer is `429` (`RATE_LIMITED`) with a `Retry-After` header.
         */
        post: operations["create_import_api_v1_taxonomy_imports_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/starter-syllabuses": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The built-in syllabuses a coaching can start from
         * @description Owner and admins. Each one is a ready-made file in the import format; preview it with `POST /taxonomy/starter-syllabuses/{key}/imports`.
         */
        get: operations["list_starter_syllabuses_api_v1_taxonomy_starter_syllabuses_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/starter-syllabuses/{key}/imports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * See what a built-in syllabus would do
         * @description Owner and admins. Makes the same preview as uploading the built-in file yourself: **nothing in the syllabus changes** until the preview is applied, and items the coaching already has are listed as unchanged. Counts towards the same upload limits (`429`, `RATE_LIMITED`). Send an `Idempotency-Key` so a retry returns the same preview.
         */
        post: operations["create_starter_import_api_v1_taxonomy_starter_syllabuses__key__imports_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/imports/{import_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One import preview: its totals */
        get: operations["read_import_api_v1_taxonomy_imports__import_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/imports/{import_id}/rows": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The rows of an import preview, in file order
         * @description Filter with `status=ERROR` to see only what needs fixing.
         */
        get: operations["read_import_rows_api_v1_taxonomy_imports__import_id__rows_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/taxonomy/imports/{import_id}/apply": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Apply an import preview to the syllabus
         * @description Owner and admins. Adds the new items and fills in the changed ones, **all or nothing**, exactly as the preview listed them. Nothing is removed, renamed, retired or restored. Applying a preview that is already applied changes nothing and returns it again. Refused if any row is an error, if there is nothing to do, or if it would add or change more than 5,000 rows at once (`IMPORT_INVALID`); and if the syllabus has changed since the preview was made (`IMPORT_STALE`): upload the file again.
         */
        post: operations["apply_import_api_v1_taxonomy_imports__import_id__apply_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/exams": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Exams, in name order
         * @description Retired exams are included unless you ask for `state=ACTIVE`, which is what a picker for a new question should do.
         */
        get: operations["list_exams_api_v1_exams_get"];
        put?: never;
        /**
         * Add an exam
         * @description Owner and admins. Send an `Idempotency-Key` so a retry after a lost response returns the same exam instead of failing.
         */
        post: operations["create_exam_api_v1_exams_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/exams/{exam_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One exam
         * @description The ETag is its revision, for changes that need `If-Match`.
         */
        get: operations["get_exam_api_v1_exams__exam_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Rename an exam or change its short code
         * @description Send the ETag you last read in `If-Match`.
         */
        patch: operations["update_exam_api_v1_exams__exam_id__patch"];
        trace?: never;
    };
    "/api/v1/exams/{exam_id}/deprecate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Retire an exam
         * @description It can no longer be chosen for new questions; questions that use it keep it.
         */
        post: operations["deprecate_exam_api_v1_exams__exam_id__deprecate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/exams/{exam_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Bring a retired exam back */
        post: operations["restore_exam_api_v1_exams__exam_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sources": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Sources, in name order
         * @description Filter by `kind`. Retired sources are included unless you ask for `state=ACTIVE`.
         */
        get: operations["list_sources_api_v1_sources_get"];
        put?: never;
        /**
         * Add a source
         * @description Owner and admins. Send an `Idempotency-Key` so a retry after a lost response returns the same source instead of failing.
         */
        post: operations["create_source_api_v1_sources_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sources/{source_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One source
         * @description The ETag is its revision, for changes that need `If-Match`.
         */
        get: operations["get_source_api_v1_sources__source_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Rename a source
         * @description Send the ETag you last read in `If-Match`. The kind never changes.
         */
        patch: operations["update_source_api_v1_sources__source_id__patch"];
        trace?: never;
    };
    "/api/v1/sources/{source_id}/deprecate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Retire a source
         * @description It can no longer be chosen for new questions; questions that use it keep it.
         */
        post: operations["deprecate_source_api_v1_sources__source_id__deprecate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/sources/{source_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Bring a retired source back */
        post: operations["restore_source_api_v1_sources__source_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/bulk/labels": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Set labels on many questions
         * @description Changes only the labels sent, on up to 100 working copies; `if_match` is not needed. A published question is skipped. A change that would add a mistake to a question's labels is refused for that question. Use `dry_run=true` for a preview.
         */
        post: operations["bulk_label_questions_api_v1_questions_bulk_labels_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/bulk/submit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send many questions for review
         * @description Each item needs `if_match`; a preview without it returns the `etag` to send. Up to 100 questions; each is done or refused on its own, exactly as the single action would. Use `dry_run=true` for a preview.
         */
        post: operations["bulk_submit_questions_api_v1_questions_bulk_submit_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/bulk/archive": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Archive many questions
         * @description Its author or an admin only. Up to 100 questions; each is done or refused on its own, exactly as the single action would. Use `dry_run=true` for a preview.
         */
        post: operations["bulk_archive_questions_api_v1_questions_bulk_archive_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/bulk/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore many archived questions
         * @description Its author or an admin only. Up to 100 questions; each is done or refused on its own, exactly as the single action would. Use `dry_run=true` for a preview.
         */
        post: operations["bulk_restore_questions_api_v1_questions_bulk_restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/export/qbg": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Published questions as HTML with native MathML, for QBG (Q-06)
         * @description Owner and admins. Each question is followed by its solution. All or nothing: if any question cannot be written faithfully, nothing is, and every reason is listed.
         */
        post: operations["export_qbg_api_v1_questions_export_qbg_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Questions you may open, newest first
         * @description Your own drafts; admins and people with the edit-others grant see every draft in the coaching (`mine=true` narrows it to their own). Archived questions are left out unless you ask for `archived=true`, which lists only them. Each row carries the number of findings by level; open a question for the findings themselves. `extra=key:value`, `has_extra=key`, `flag=name` and `no_flag=name` narrow it by extras (admins and the Owner only, 403 otherwise); a question with an open blocking flag shows an `incomplete` finding.
         */
        get: operations["list_questions_api_v1_questions_get"];
        put?: never;
        /**
         * Start a question
         * @description Anyone in the coaching. A draft with gaps is saved; the findings in the answer say what is missing. Send an `Idempotency-Key` so a retry after a lost response returns the same question instead of making a second one.
         */
        post: operations["create_question_api_v1_questions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/variant": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Save as variant (L-06)
         * @description Start a private draft linked to the version you can open. Omit the body to copy its content or supply edited content. The source language and registered labels carry over. Retry with the same Idempotency-Key to recover the draft.
         */
        post: operations["save_as_variant_api_v1_questions__question_id__variant_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/by-code/{code}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One question, found by its code
         * @description Typed codes are forgiven: lower case, spaces and dashes are fine.
         */
        get: operations["get_question_by_code_api_v1_questions_by_code__code__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One question
         * @description The ETag is the working revision, for the changes that need `If-Match`.
         */
        get: operations["get_question_api_v1_questions__question_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/family": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Translations and variants in this question's family (L-06)
         * @description Up to 200 readable members, root first then by code. A hidden source has a null source_id. Truncated means there are more readable members.
         */
        get: operations["get_family_api_v1_questions__question_id__family_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/variants": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The questions made as variants of this one (H-11)
         * @description Newest first, only those you may open. Each names the version of this question it was made from.
         */
        get: operations["list_variants_api_v1_questions__question_id__variants_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/working-revision": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Autosave: replace the working content
         * @description Send the whole content and the ETag you last read in `If-Match`. A save from a stale screen is refused (412) instead of overwriting newer work. Gaps and mistakes are saved and come back as findings. Not written to the audit log (it would bury it).
         */
        put: operations["save_working_revision_api_v1_questions__question_id__working_revision_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/checkpoints": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Save a checkpoint
         * @description Freezes the working revision for good (with a hash of its content) and starts a new working revision as a copy. The answer is that new working revision; its ETag is for the next save. `Location` is the frozen revision.
         */
        post: operations["save_checkpoint_api_v1_questions__question_id__checkpoints_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/revisions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The saved revisions, newest first
         * @description The working revision on top, then the checkpoints. Contents are not included; open one revision for its content.
         */
        get: operations["list_revisions_api_v1_questions__question_id__revisions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/revisions/{number}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One revision of the current version
         * @description Read-only. Findings are computed as of now, with today's rules.
         */
        get: operations["get_revision_api_v1_questions__question_id__revisions__number__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/archive": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Archive a question
         * @description Hides it from the default list and stops edits; the code stays reserved and the question can still be read. Its author or an admin only. Doing it twice is harmless.
         */
        post: operations["archive_question_api_v1_questions__question_id__archive_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore an archived question
         * @description Its author or an admin only. Doing it twice is harmless.
         */
        post: operations["restore_question_api_v1_questions__question_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/submit": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send the question for review
         * @description Freezes the working revision as the one under review and makes the question readable by every member of the coaching. Send the working revision's ETag (`rev-N`) in `If-Match`. Things still to do are allowed; mistakes (`error` findings) are refused with `QUESTION_HAS_ERRORS`. The editor is read-only until the question is withdrawn.
         */
        post: operations["submit_question_api_v1_questions__question_id__submit_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/withdraw": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Take the question back from review to edit it
         * @description From in review, passed QC or approved, back to draft. The decisions so far stay in the history. Send the workflow ETag (`flow-N`, from the question) in `If-Match`.
         */
        post: operations["withdraw_question_api_v1_questions__question_id__withdraw_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/return": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send the question back to its author
         * @description From in review (QC grant), passed QC (approve grant) or approved (publish grant). Needs one or more reasons from the list and a note of at least 10 characters (`RETURN_REASON_REQUIRED`). The question becomes the author's draft again. Send the workflow ETag (`flow-N`) in `If-Match`.
         */
        post: operations["return_question_api_v1_questions__question_id__return_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/pass-qc": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Pass quality control
         * @description Quality control accepts the frozen revision. Allowed only when it has no `error` and no `incomplete` finding against the coaching's current lists and limits (`PUBLICATION_CHECKLIST_FAILED`). Send the workflow ETag (`flow-N`) in `If-Match`.
         */
        post: operations["pass_qc_question_api_v1_questions__question_id__pass_qc_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Approve the question
         * @description Approves the revision that passed QC. The publication checklist is checked again, because the lists or limits may have changed since QC (`PUBLICATION_CHECKLIST_FAILED`). Send the workflow ETag (`flow-N`) in `If-Match`.
         */
        post: operations["approve_question_api_v1_questions__question_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/publish": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Publish the approved question
         * @description Publishes the approved revision; from then on the version never changes. The publication checklist is checked again, because the lists or limits may have changed since QC (`PUBLICATION_CHECKLIST_FAILED`). The names of its labels are kept with the publication. Send the workflow ETag (`flow-N`) in `If-Match`.
         */
        post: operations["publish_question_api_v1_questions__question_id__publish_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/start-correction": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start a correction of a published question
         * @description Starts the next version of the same question (same code) as a draft copy of the published text. The published version stays what everyone reads until the new one is published. Only one correction can be open (`CORRECTION_ALREADY_OPEN`, with `details.version_id`). Send the published version's workflow ETag (`flow-N`) in `If-Match`.
         */
        post: operations["start_correction_question_api_v1_questions__question_id__start_correction_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Who did what to a question, oldest first (E-09)
         * @description The start of the question, each saved checkpoint, every review step (a return with its reasons and note), the start of a correction, and archive and restore. Only the versions you may read are included: the steps of a correction that is still a private draft are not listed to someone who may read only the published version.
         */
        get: operations["get_history_api_v1_questions__question_id__history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/diff": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What changed between two saved texts of a question (E-08)
         * @description `from` and `to` are revision ids (from the history or the revision list); both must belong to this question, and each is checked on its own against what you may read. Changed prose comes with word-level segments; an equation or picture counts as one item.
         */
        get: operations["get_diff_api_v1_questions__question_id__diff_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/extras": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The extras of a question (L-02)
         * @description Registered labels, flags (`flag.*`) and working notes (`src.*`, `qc.*`, `tmp.*`), in key order. They sit outside the question's text.
         */
        get: operations["list_extras_api_v1_questions__question_id__extras_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/extras/{key}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set one extra of a question (L-02)
         * @description Replaces the value if the key is set. The change is audited with the old and new value. Changing an extra never changes the question's text or its ETag.
         */
        put: operations["put_extra_api_v1_questions__question_id__extras__key__put"];
        post?: never;
        /**
         * Delete one extra of a question (L-02)
         * @description 404 `EXTRA_NOT_FOUND` if the question has no such extra. Audited.
         */
        delete: operations["delete_extra_api_v1_questions__question_id__extras__key__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/question-extras/delete": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Delete one extra from every question that matches a filter (L-02)
         * @description Needs at least one filter (`EXTRA_FILTER_REQUIRED`). The default is a dry run that counts and shows a sample; a real run must repeat the count (`confirm_count`), and answers 409 `EXTRA_COUNT_MISMATCH` with the current count if it changed. One audit event.
         */
        post: operations["delete_by_filter_api_v1_question_extras_delete_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/question-extras/registry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The registered labels and the key rules (L-02)
         * @description What the Extras panel needs to draw a proper field for each label.
         */
        get: operations["registry_api_v1_question_extras_registry_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/question-extras/tags": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Tags already used under a tags label (L-02)
         * @description For the suggestions on the Extras panel. 422 `EXTRA_KEY_UNKNOWN` if the key is not a registered label that holds tags.
         */
        get: operations["used_tags_api_v1_question_extras_tags_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/duplicates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Possible duplicates of a question (D-16)
         * @description Questions of this coaching with the same content (`EXACT`) or very similar text (`NEAR`), at most 20 of each, never archived ones, never another coaching's, and only ones you may open, with the newest decision about each. A person decides whether they are duplicates; nothing is merged or changed.
         */
        get: operations["get_duplicates_api_v1_questions__question_id__duplicates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/duplicates/decisions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Record whether a question is a duplicate of another (D-16)
         * @description For the text as it is now: an edit that changes the question needs a new decision, and a newer decision replaces an older one (both are kept). The author, admins, edit-others holders and quality control may decide. An exact match with no `NOT_DUPLICATE` decision, or a `DUPLICATE_OF`, blocks Pass QC (`QC_BLOCKED_DUPLICATE`). Nothing is merged or deleted.
         */
        post: operations["decide_duplicate_api_v1_questions__question_id__duplicates_decisions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Passages you may open, newest first
         * @description Your own drafts; admins and people with the edit-others grant see every passage in the coaching (`mine=true` narrows it to their own).
         */
        get: operations["list_passages_api_v1_passages_get"];
        put?: never;
        /**
         * Start a passage
         * @description Anyone in the coaching. A passage is shared text that several questions sit under; it has no public code. Leave `content` out to start an empty one. Send an `Idempotency-Key` so a retry after a lost response returns the same passage.
         */
        post: operations["create_passage_api_v1_passages_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages/{passage_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One passage
         * @description The ETag is the working revision, for the changes that need `If-Match`.
         */
        get: operations["get_passage_api_v1_passages__passage_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages/{passage_id}/working-revision": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Autosave: replace the working content
         * @description Send the whole content and the ETag you last read in `If-Match`. A save from a stale screen is refused (412) instead of overwriting newer work. Gaps and mistakes are saved and come back as findings.
         */
        put: operations["save_working_revision_api_v1_passages__passage_id__working_revision_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages/{passage_id}/checkpoints": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Save a checkpoint
         * @description Freezes the working revision for good (with a hash of its content) and starts a new working revision as a copy. The answer is that new working revision, whose `latest_checkpoint` is the revision just frozen: the one a child question pins.
         */
        post: operations["save_checkpoint_api_v1_passages__passage_id__checkpoints_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages/{passage_id}/revisions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The saved revisions, newest first
         * @description The working revision first, then the checkpoints.
         */
        get: operations["list_revisions_api_v1_passages__passage_id__revisions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passages/{passage_id}/children": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The questions under a passage
         * @description Each question that pins a checkpoint of this passage, in the order of its number, with the checkpoint it was written with and whether the passage has a newer one (`is_current` false). Questions are drafts of their authors, so ones you may not open are not listed; `hidden_count` says how many. A very long list is cut after 500 children and `truncated` says so.
         */
        get: operations["list_children_api_v1_passages__passage_id__children_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/passage-revisions/{revision_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One checkpoint of a passage, by its id
         * @description What a child question pins in `context.passage_revision_id`. Any member of the coaching may read it, because the questions under it show it; a draft (working) revision is not served here and answers 404.
         */
        get: operations["get_checkpoint_api_v1_passage_revisions__revision_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/settings/answer-rules": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The answer limits of the coaching
         * @description Owner and admins. The built-in values, the widest range each setting may take, and what this coaching changed (for itself and for particular exams). The ETag is for the save. A changed limit never rewrites a saved revision; it only changes what the findings say.
         */
        get: operations["get_answer_rules_api_v1_settings_answer_rules_get"];
        /**
         * Change the answer limits of the coaching
         * @description Owner and admins. Send everything that differs from the built-in values, with the ETag you last read in `If-Match` (`"rev-0"` before the first save); a save from a stale screen is refused (412). A minimum above its maximum, a value outside its bounds, an unknown setting or an exam that is not this coaching's is refused with every problem listed (`ANSWER_RULES_INVALID`). The change is written to the audit log.
         */
        put: operations["save_answer_rules_api_v1_settings_answer_rules_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/settings/review": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The review rules of the coaching
         * @description Owner and admins. Whether the reviewer must differ from the person who sent a question in (E-03), and how many active members can pass QC and approve. The ETag is for the save.
         */
        get: operations["get_review_settings_api_v1_settings_review_get"];
        /**
         * Change the review rules of the coaching
         * @description Owner and admins. With `reviewer_must_differ` on, the person who sent a version for review may not pass QC on it or approve it (`REVIEWER_IS_AUTHOR`); they may still withdraw it. Send the ETag you last read in `If-Match` (`"rev-0"` before the first save). Turning it on is refused while fewer than two people can pass QC or fewer than two can approve, since nothing could then be published (`REVIEW_SETTING_WOULD_BLOCK`, with the counts in `details`). Turning it off is always allowed. The change is written to the audit log.
         */
        put: operations["save_review_settings_api_v1_settings_review_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/template": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** A question's template (Q-08) */
        get: operations["get_template_api_v1_questions__question_id__template_get"];
        /**
         * Save the value ranges and answer formula of a template (Q-08)
         * @description The question's text holds `[[name]]` where a value goes, and may use `[[answer]]` in the solution.
         */
        put: operations["put_template_api_v1_questions__question_id__template_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/template/versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Preview or make versions of a template (Q-08) */
        post: operations["make_versions_api_v1_questions__question_id__template_versions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/equations/from-mathml": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Turn a pasted MathML equation into LaTeX
         * @description Anyone who may write questions. Stateless: nothing is saved. The result is a suggestion for the equation box; a person checks it. An equation with a part we do not convert is refused whole (`MATHML_NOT_SUPPORTED`), never guessed.
         */
        post: operations["from_mathml_api_v1_equations_from_mathml_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/notifications": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Your notifications, newest first (I-01)
         * @description The screen reads this on load and about once a minute. A person sees and marks only their own notifications; another person's is not found.
         */
        get: operations["list_notifications_api_v1_notifications_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/notifications/unread-count": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * How many notifications you have not read (the bell)
         * @description A person sees and marks only their own notifications; another person's is not found.
         */
        get: operations["unread_count_api_v1_notifications_unread_count_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/notifications/read-all": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Mark all your notifications as read
         * @description Safe to repeat: a second call marks nothing and answers `updated: 0`.
         */
        post: operations["read_all_api_v1_notifications_read_all_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/notifications/{notification_id}/read": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Mark one notification as read
         * @description Safe to repeat: the first read time stays. A person sees and marks only their own notifications; another person's is not found.
         */
        post: operations["read_one_api_v1_notifications__notification_id__read_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/questions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The bank: questions with filters and a total (F-01, F-02)
         * @description The most recently changed first. Each question shows the version everyone reads: the published one if there is one, else the newest. Filters combine with AND; give a filter several times to match any of its values. `total` counts every match, not only this page. Use `option_count` for choice options (including matching mappings), `statement_count` for multiple statements and `list_rows` and `list_cols` for left and right matching items. These counts accept repeated exact values. Unknown or inapplicable counts are null. `has_picture` includes images in options and solutions. `char_count_min` and `char_count_max` are inclusive bounds on normalized search text (up to 20,000 characters). Family counts include readable members across the live bank and archive. Translation and variant counts exclude the row itself. Use `has_variants` for a nonzero variant count, `has_translation=hi` for a published Hindi translation anywhere in the family (including this row), and `family_size_min` for a minimum including this row. Repeat `origin` to match ORIGINAL, MODIFIED, VARIANT or TRANSLATION. Languages are distinct and published only. A draft, or a returned question, is listed only to its author, admins and holders of the edit-others grant; to everyone else it does not exist. `archived=true` lists the archive.
         */
        get: operations["list_bank_api_v1_bank_questions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/similar": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Questions close in meaning to one question (F-04, Find similar)
         * @description Closest first, by meaning rather than by words, among the questions you may read (never archived ones, never the question itself). Each has `closeness` in words; admins also get the `distance`. Needs an admin to have switched Find similar on (`FIND_SIMILAR_OFF`) and the question to have been prepared (`EMBEDDING_NOT_READY`, usually a few seconds after a save). Evidence only: it changes nothing.
         */
        get: operations["find_similar_api_v1_bank_similar_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/questions/by-code/{code}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One question of the bank, found by its code (F-02)
         * @description Typed codes are forgiven: lower case, spaces and dashes are fine, and `O`, `I` and `L` read as `0`, `1` and `1`. Another coaching's code, a code that does not exist and a private draft that is not yours all answer 404.
         */
        get: operations["get_by_code_api_v1_bank_questions_by_code__code__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/trends": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Past papers: chapter and concept weight per year (Q-04)
         * @description Counts the published past-year questions of one exam in this coaching's bank, by year, chapter and main concept. One language is counted at a time, so a translation is not counted twice. It reflects only the past papers the bank holds.
         */
        get: operations["past_paper_trends_api_v1_bank_trends_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/coverage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Where the bank is thin: published questions by concept, difficulty and format (Q-02)
         * @description One subject, by main concept, one language at a time.
         */
        get: operations["coverage_map_api_v1_bank_coverage_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/concept-counts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * How many questions carry each concept of a subject (C-07)
         * @description Counts only questions you may see, the same ones the bank lists for the filter `concept_id`: a concept merged into another is counted under that one. Archived questions are not counted. One call per subject, so a screen does not ask once per concept.
         */
        get: operations["concept_counts_api_v1_bank_concept_counts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/bank/flags": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The flags in the live bank, with how many questions carry each (M14 14j, L-02)
         * @description Admins and the Owner only. Counts the questions you see in the live bank; the most used flag first. Filter the bank by one with `flag=name`.
         */
        get: operations["list_bank_flags_api_v1_bank_flags_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/review/queue": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The review queue, oldest first (E-05)
         * @description What waits for QC, approval or publication, the longest-waiting first. For people who hold at least one of the QC, approve and publish grants, and for admins. A question that is still a draft, or that came back to someone else, is never shown. `state` picks one view; `CHANGES_REQUESTED` is the questions you sent in that came back, and it is yours alone. Left out, you get everything that waits. Each row is the newest version of its question; a correction shows as version 2 or more. The labels and language are those of the text the reviewers act on. `author_id` is whoever sent that version in.
         */
        get: operations["get_queue_api_v1_review_queue_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/review/queue/counts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * How many wait at each step
         * @description The size of each tab of the queue, not narrowed by any filter. For people who hold at least one of the QC, approve and publish grants, and for admins. A question that is still a draft, or that came back to someone else, is never shown.
         */
        get: operations["get_counts_api_v1_review_queue_counts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/review/reviewers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Reviewers: their subjects and how fast they decide (Q-07)
         * @description Owner and admins. Everyone with a subject or a review step in the last 30 days.
         */
        get: operations["get_reviewers_api_v1_review_reviewers_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/review/reviewers/{user_id}/subjects": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Choose whose review items go to this member (Q-07)
         * @description Owner and admins. Narrows their "my subjects" view; it gives no permission.
         */
        put: operations["put_subjects_api_v1_review_reviewers__user_id__subjects_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/keys": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Which provider keys the coaching has stored (H-02)
         * @description Owner and admins. One entry per provider: whether a key is stored and its last four characters. **A key is never returned.** `encryption_ready` is false when the server has no master encryption key, and then no key can be stored.
         */
        get: operations["list_keys_api_v1_ai_keys_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/keys/{provider}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Store or replace the coaching's key for a provider (H-02)
         * @description Owner and admins. The key is sealed on the server with the master encryption key and cannot be read back: write-only. Replacing a key replaces it for every run from now on. The change is written to the audit log with the last four characters only.
         */
        put: operations["set_key_api_v1_ai_keys__provider__put"];
        post?: never;
        /**
         * Remove the coaching's key for a provider
         * @description Owner and admins. AI runs that need this provider stop working until a key is stored again. Written to the audit log.
         */
        delete: operations["delete_key_api_v1_ai_keys__provider__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/models": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The coaching's AI models, as the providers list them (H-17)
         * @description Owner and admins. Every model the providers' lists have shown for this coaching, with the facts a run relies on (**effective**: the admin's entry where there is one, else the provider's, else unknown) and whether it is enabled. `providers` says when each list was last fetched and how the last try ended. A model the provider no longer lists stays here as `available: false`.
         */
        get: operations["list_models_api_v1_ai_models_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/models/refresh": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Fetch a provider's model list again (H-17)
         * @description Owner and admins. Starts a background job that asks the provider for its list with the coaching's stored key and updates the rows. Pressing it twice in a minute starts one job. Read `providers` in the model list to see when it finished and whether it worked; a failure is not retried by itself.
         */
        post: operations["refresh_models_api_v1_ai_models_refresh_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/models/{model_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Enable or disable a model, or set the admin's own facts about it (H-03, H-17)
         * @description Owner and admins. `enabled` offers the model to faculty (a model the provider no longer lists cannot be enabled: `AI_MODEL_UNAVAILABLE`). `overlay` holds the admin's own capability and price entries, which win over the provider's; send only what changes, and `null` to remove one. Send the ETag you last read in `If-Match`. Written to the audit log.
         */
        patch: operations["update_model_api_v1_ai_models__model_id__patch"];
        trace?: never;
    };
    "/api/v1/ai/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The dollar-to-rupee rate and the default monthly budget (H-05)
         * @description Owner and admins. `revision` is also sent as the ETag. A coaching that has never saved has revision 0 and no rate or budget.
         */
        get: operations["get_settings_api_v1_ai_settings_get"];
        /**
         * Set the rate and the default monthly budget (H-05)
         * @description Owner and admins. Replaces both values (`null` = not set). Providers bill in US dollars and budgets are in rupees, so a budget cannot be applied until a rate is entered. Send the ETag you last read in `If-Match` (`"rev-0"` before the first save). Written to the audit log.
         */
        put: operations["put_settings_api_v1_ai_settings_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/operations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The model and mode offered first for each operation (H-03)
         * @description Owner and admins. Always the four operations (`TAG`, `TRANSLATE`, `SOLVE`, `VERIFY`). `problem` says when the chosen model cannot be used today (it was disabled or the provider stopped listing it).
         */
        get: operations["get_operations_api_v1_ai_operations_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/operations/{operation}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Choose the model, mode and fallbacks for an operation (H-03, H-04)
         * @description Owner and admins. Replaces the setting of one operation. The first model and each fallback must be enabled, listed by the provider and able to return JSON; Economy only for a model marked as offering batch runs. At most two fallbacks; a model appears once. Send the operation's `revision` as the ETag (`"rev-0"` before the first save). Written to the audit log.
         */
        put: operations["put_operation_api_v1_ai_operations__operation__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/budgets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Members who have a monthly budget of their own (H-05)
         * @description Owner and admins. Everyone else has the default from the settings.
         */
        get: operations["get_budgets_api_v1_ai_budgets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/budgets/{user_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Give a member a monthly budget of their own (H-05)
         * @description Owner and admins. In rupees; `0` means the person may not use AI. Send the member's budget `revision` as the ETag (`"rev-0"` when they have none yet). Written to the audit log.
         */
        put: operations["put_budget_api_v1_ai_budgets__user_id__put"];
        post?: never;
        /**
         * Take a member's own budget away (H-05)
         * @description Owner and admins. The coaching's default applies to the member again. Send the budget's `revision` as the ETag. Written to the audit log.
         */
        delete: operations["delete_budget_api_v1_ai_budgets__user_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/embedding": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Whether Find similar is on, with which model and cap (F-04)
         * @description Owner and admins.
         */
        get: operations["get_embedding_api_v1_ai_embedding_get"];
        /**
         * Switch Find similar on or off; choose the model and the monthly cap (F-04)
         * @description Owner and admins. Replaces all three. To be on, the model must be an enabled embedding model of a provider whose key is stored (OpenAI or Google). The admin who switches it on, or chooses another model, is charged for embedding. When on, the text of the coaching's questions is sent to that provider. Send the ETag you last read in `If-Match` (`"rev-0"` before the first save). Written to the audit log.
         */
        put: operations["save_embedding_api_v1_ai_embedding_put"];
        post?: never;
        /**
         * Delete everything Find similar prepared (F-04)
         * @description Owner and admins, and only while Find similar is off. Removes every question's vector of this coaching; the switch, the model and the month's spending stay. Written to the audit log.
         */
        delete: operations["delete_embeddings_api_v1_ai_embedding_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/embedding/backfill": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Prepare the rest of the bank for Find similar, or see the cost first (F-04)
         * @description Owner and admins. With `dry_run=true` (the default) nothing starts: the answer says how many questions are still to prepare and the most it could cost. Without it, a preparation starts in the background, charged like every embedding, and stops by itself at the monthly cap or the budget (`GET /ai/embedding` shows progress and why it stopped). Starting while one is going changes nothing. Written to the audit log.
         */
        post: operations["start_backfill_api_v1_ai_embedding_backfill_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/embedding/backfill/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop preparing the bank (F-04)
         * @description Owner and admins. The batch being sent finishes; no further batch starts. Harmless when nothing is going.
         */
        post: operations["cancel_backfill_api_v1_ai_embedding_backfill_cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/variant-requests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Ask the AI for variants of a question, or see the cost first (H-11)
         * @description Up to 10 variants in all, in groups of how many, which format and which difficulty, with one optional instruction. With `dry_run=true` (the default) nothing starts and the answer is the most it could cost. Otherwise one model call per variant runs in the background, charged to you; each answer is checked and becomes a proposal or is dropped with a reason. Nothing is created until you apply a proposal. One request per question at a time. Written to the audit log.
         */
        post: operations["start_variants_api_v1_questions__question_id__variant_requests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/variant-requests/{request_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * A variant request: its state, cost and proposals (H-11)
         * @description The person who asked, and admins. Ask again to follow it while it runs.
         */
        get: operations["get_variant_request_api_v1_variant_requests__request_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/variant-requests/{request_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop a variant request (H-11)
         * @description The variants not yet asked for are not asked for; the one being asked finishes. Harmless when it has ended.
         */
        post: operations["cancel_variant_request_api_v1_variant_requests__request_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/variant-requests/{request_id}/apply": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Keep variants: each becomes a draft question of yours (H-11)
         * @description The person who asked, or an admin. Each variant ticked becomes a new draft question of yours with the source's labels, linked to the source as a variant. Nothing is submitted or published. Keeping one twice returns the draft made the first time. If the question changed since the variants were made, they are `OUT_OF_DATE`: ask again.
         */
        post: operations["apply_variants_api_v1_variant_requests__request_id__apply_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/usage/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Your own AI usage and what is left of your budget this month (H-05)
         * @description Any member of the coaching. Costs are US dollars (what providers bill) and rupees at the rate in force when each was recorded; runs in progress count at their estimate.
         */
        get: operations["my_usage_api_v1_ai_usage_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/usage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Everyone's AI usage for a month (H-05, H-06)
         * @description Owner and admins. One row per member who has usage or a budget of their own that month, with their budget and state.
         */
        get: operations["usage_api_v1_ai_usage_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/usage/adjustments": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Correct a member's usage this month after reading the provider's invoice (H-06)
         * @description Owner and admins. Adds an entry (positive or negative dollars) to this month; the ledger is never edited, so a mistake is corrected by another adjustment. Written to the audit log. Returns the member's new standing.
         */
        post: operations["adjust_usage_api_v1_ai_usage_adjustments_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/quality": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Is the AI helping? Outcomes by operation, model and prompt (H-16)
         * @description For the Owner and admins. Counts and shares of finished runs in a date range (India time; the last 30 days when left out), grouped by operation, model and prompt version. Test runs, cancelled runs and runs that have not finished are left out and counted separately. **Applied**: of the runs that suggested a change a person must apply (solve, verify, translate), how many were applied. **Kept as is**: of the fields the AI wrote (tagging fills labels at once, an applied solve writes the answer and the solution), how many are unchanged in the revision first sent for review. A row with fewer than 20 runs is marked `too_few`. Never any question text.
         */
        get: operations["get_quality_api_v1_ai_quality_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/locked": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The parts of a prompt nobody can edit (PL-02)
         * @description Any member. The safety preamble every prompt is sent with, and for each operation the placeholders its instructions may (and must) use. The output format is fixed by the system too, so a prompt edit cannot break how the answer is read.
         */
        get: operations["locked_parts_api_v1_ai_prompts_locked_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The prompts you can see, with the version in use (PL-01)
         * @description Platform defaults, the coaching's prompts and your own personal prompts (admins also see everyone's personal prompts). For a coaching prompt, `update_available` is set when the platform has a newer default than the one it was based on (PL-10).
         */
        get: operations["list_prompts_api_v1_ai_prompts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/validate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Check instructions without saving them (PL-05)
         * @description Any member. Lists every problem at once: an unknown placeholder, a missing required one, too long, or something that looks like a key. Saving runs the same check.
         */
        post: operations["validate_api_v1_ai_prompts_validate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/diff": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What changed between two versions (PL-08)
         * @description Any member, for versions they can see. Line by line; the two must be versions of the same operation.
         */
        get: operations["compare_api_v1_ai_prompts_diff_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One prompt, with its ETag (PL-01) */
        get: operations["get_template_api_v1_ai_prompts_templates__template_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}/versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every saved version of a prompt, newest first (PL-03) */
        get: operations["list_versions_api_v1_ai_prompts_templates__template_id__versions_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/versions/{version_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One saved version with its full text (PL-02) */
        get: operations["get_version_api_v1_ai_prompts_versions__version_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/versions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Save instructions as a new version (PL-03, PL-04, PL-05)
         * @description Saves a new version; it is **not** used until activated. A change note is required. Personal prompts need a `name` the first time. The coaching's prompts need the `MANAGE_AI_PROMPTS` grant; the platform's need a platform admin. Written to the audit log.
         */
        post: operations["save_version_api_v1_ai_prompts_versions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}/activate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Use a saved version, or go back to an older one (PL-07, PL-09)
         * @description The coaching's prompts need the `MANAGE_AI_PROMPTS` grant. An older version than the current one is a rollback. The previous version is kept and the coaching's admins get an in-app notice. Send the prompt's `revision` as the ETag. A personal prompt is not activated: it is picked when you run.
         */
        post: operations["activate_api_v1_ai_prompts_templates__template_id__activate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}/reset": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Remove the coaching's override and use the platform default (PL-09)
         * @description The coaching's prompt keeps its versions but stops being used. Send the prompt's `revision` as the ETag.
         */
        post: operations["reset_api_v1_ai_prompts_templates__template_id__reset_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}/adopt-default": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Take the platform's newer default as the coaching's own (PL-10)
         * @description Saves the platform's newer default as a new version of the coaching's prompt and activates it. Send the prompt's `revision` as the ETag.
         */
        post: operations["adopt_default_api_v1_ai_prompts_templates__template_id__adopt_default_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/prompts/templates/{template_id}/dismiss-update": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Keep the coaching's own prompt and stop showing the newer default (PL-10) */
        post: operations["dismiss_update_api_v1_ai_prompts_templates__template_id__dismiss_update_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/glossary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The coaching translation glossary (H-14)
         * @description Owner and admins. Terms the coaching wants translated one fixed way, per target language. A translation run is given the entries whose source term appears in the question.
         */
        get: operations["list_glossary_api_v1_ai_glossary_get"];
        put?: never;
        /**
         * Add a term (H-14)
         * @description Owner and admins. A term has one entry per language, ignoring case. Written to the audit log.
         */
        post: operations["add_term_api_v1_ai_glossary_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/glossary/{entry_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Change a term (H-14)
         * @description Owner and admins. Replaces the terms and note of an entry; its language stays. Send the entry `revision` as the ETag. Written to the audit log.
         */
        put: operations["change_term_api_v1_ai_glossary__entry_id__put"];
        post?: never;
        /**
         * Remove a term (H-14)
         * @description Owner and admins. Send the entry `revision` as the ETag. Written to the audit log.
         */
        delete: operations["remove_term_api_v1_ai_glossary__entry_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/options": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The models and starting choices for the run dialog (H-03, H-17)
         * @description Any member. Only what a run would accept today: models that are enabled, still listed by their provider, able to return structured answers and with a key stored, and the model and mode offered first for each operation. Keys, fallbacks and admin entries are not shown.
         */
        get: operations["run_options_api_v1_ai_options_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/ai/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The AI runs on a question (AI history)
         * @description The person's own runs on this question, newest first; admins see everyone's.
         */
        get: operations["list_runs_api_v1_questions__question_id__ai_runs_get"];
        put?: never;
        /**
         * Run an AI operation on a question (H-04, H-07)
         * @description Runs now and returns the finished run. With `mode` ECONOMY it returns at once with the run `QUEUED`: it is finished later in the background (about half price) and the person is notified. **A run that failed is still a 201** with `status` FAILED and an `error_code`: the run is the record. The budget is reserved first and the request is refused with `AI_BUDGET_EXCEEDED` when it would pass the person's monthly budget. Tagging fills the chapter, topic, main concept, difficulty and Bloom level of the working revision, only if the question has not changed since the run began (otherwise `apply_status` is OUT_OF_DATE and nothing is written). `test` never writes.
         */
        post: operations["start_run_api_v1_questions__question_id__ai_runs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One AI run
         * @description The person's own run, or any run for an admin.
         */
        get: operations["get_run_api_v1_ai_runs__run_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/runs/{run_id}/apply": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Apply a suggested answer or correction (H-09, H-10)
         * @description Applies what a solve or verify run suggested, after the person has seen old and new. Only to the exact revision the run read: if the question has changed since, the run becomes `OUT_OF_DATE` and nothing is written. The person must still be able to edit the question. Written to the audit log.
         */
        post: operations["apply_run_api_v1_ai_runs__run_id__apply_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/runs/{run_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Cancel an Economy run that is still waiting (H-18)
         * @description Before it reaches the provider the run simply ends and its reservation is given back. After that the intent is recorded and the provider is asked to stop; **a result that still arrives is kept and charged but never applied**.
         */
        post: operations["cancel_run_api_v1_ai_runs__run_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ai/runs/{run_id}/resolve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Settle a run whose submission is unknown (H-18)
         * @description Owner and admins. For a run in `SUBMISSION_UNKNOWN`: say what the provider's billing shows it cost (or nothing). Until then its whole reservation stays held.
         */
        post: operations["resolve_run_api_v1_ai_runs__run_id__resolve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{question_id}/answer-checks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Have two models solve a question and compare with its key (Q-01)
         * @description Costs two solve runs. Neither model sees the stored answer, nothing in the question changes, and a disagreement is listed for reviewers until one closes it.
         */
        post: operations["create_check_api_v1_questions__question_id__answer_checks_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/answer-checks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Answers that disagree with the key and are not closed (Q-01)
         * @description For people who may see the review queue. The newest 100.
         */
        get: operations["list_checks_api_v1_answer_checks_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/answer-checks/{check_id}/resolve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Close a disagreement after looking at it (Q-01) */
        post: operations["resolve_check_api_v1_answer_checks__check_id__resolve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/features": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Which features are switched on
         * @description Any signed-in user.
         */
        get: operations["list_features_api_v1_features_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Your uploaded documents, newest first
         * @description A member sees their own uploads; the Owner and admins see everyone's.
         */
        get: operations["list_files_api_v1_ingest_files_get"];
        put?: never;
        /**
         * Upload a document (G-01)
         * @description Any member. Send the file itself as the request body and its name as `file_name`: PDF, Word (.docx), JPEG, PNG, WebP or HEIC, up to 50 MB (10 MB for a picture). The kind is decided from the file's first bytes, never from its name or `Content-Type`; anything else is refused (`INGEST_FILE_INVALID`). The server keeps the original exactly as sent and queues a job; it does not open the file. A person may send a limited number of files in a short time, and a coaching may have only so many waiting to be read (`INGEST_TOO_MANY_IN_FLIGHT`). `duplicate_of` names an earlier file with exactly the same bytes; the new one is kept anyway.
         */
        post: operations["upload_file_api_v1_ingest_files_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One uploaded document */
        get: operations["read_file_api_v1_ingest_files__file_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/original": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The original file, as it was sent (G-09)
         * @description Same visibility as the file. It is always a **download** with a content type fixed by the server from the kind (never from the upload), `X-Content-Type-Options: nosniff` and a sandboxing policy, so a stored file can never run in the browser. The review screens show the server's own page pictures, not this file.
         */
        get: operations["read_original_api_v1_ingest_files__file_id__original_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/pages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The pages made from a document
         * @description Same visibility as the file. An unreadable page is listed with its code.
         */
        get: operations["read_pages_api_v1_ingest_files__file_id__pages_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/pages/{page_no}/image": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * A page as a picture
         * @description Same visibility as the file. Always the server's own re-encoded JPEG (`size=full`, or a small `thumb`), never the original, so it is safe to show. 404 for a page with no picture (a Word page).
         */
        get: operations["read_page_image_api_v1_ingest_files__file_id__pages__page_no__image_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop reading a document (G-03)
         * @description The person who sent it, or the Owner and admins. Pages already made are kept; no new page is started. A document that has already finished is refused (`INGEST_ALREADY_FINISHED`).
         */
        post: operations["cancel_file_api_v1_ingest_files__file_id__cancel_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/retry": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Read a failed or cancelled document again (G-03)
         * @description Same visibility as the file. Pages already made are kept and are not made twice. Any other state is refused (`INGEST_NOT_RETRYABLE`).
         */
        post: operations["retry_file_api_v1_ingest_files__file_id__retry_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/purge-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What deleting an original would remove and keep (G-10)
         * @description Owner and admins. Counts only; nothing is changed. Answers 404 while the feature is off (`GET /api/v1/features` lists it as `original_deletion`).
         */
        get: operations["purge_preview_api_v1_ingest_files__file_id__purge_preview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/purge": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Delete an original for good (G-10)
         * @description Owner and admins. The person types the file's name; the server checks it. The deletion runs in the background: the file, every stored version of it, its page pictures and its page text go. Questions made from it, accepted candidates and the audit log stay. Wrong name: `INGEST_PURGE_NAME_MISMATCH`. Already deleted: `INGEST_ALREADY_PURGED`. Still being made: `INGEST_PURGE_BUSY`. Answers 404 while the feature is off.
         */
        post: operations["purge_file_api_v1_ingest_files__file_id__purge_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/draw": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** See the paper this request would give, without saving */
        post: operations["draw_api_v1_quick_tests_draw_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Saved tests, newest first */
        get: operations["list_all_api_v1_quick_tests_get"];
        put?: never;
        /** Draw and save a test */
        post: operations["create_api_v1_quick_tests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/sources": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The question sources to choose from, most questions first */
        get: operations["sources_api_v1_quick_tests_sources_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/pattern/questions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * The text of previewed questions, as the paper would print them
         * @description A read, as POST because the list can be long. Questions that are not published in this coaching are left out.
         */
        post: operations["pattern_questions_api_v1_quick_tests_pattern_questions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/pattern/draw": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** See the paper a pattern would give, with what is short, without saving */
        post: operations["draw_pattern_api_v1_quick_tests_pattern_draw_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/pattern/swap": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Another question for one place: same chapter, type and difficulty band */
        post: operations["swap_api_v1_quick_tests_pattern_swap_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/pattern": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Draw a paper from a pattern and save it */
        post: operations["create_pattern_api_v1_quick_tests_pattern_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/{test_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One saved test */
        get: operations["read_api_v1_quick_tests__test_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/{test_id}/word": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The paper as a Word file, the same as the print page (M15 15e) */
        get: operations["word_file_api_v1_quick_tests__test_id__word_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/quick-tests/{test_id}/print": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The paper, then the answer key, ready to print or save as PDF */
        get: operations["print_view_api_v1_quick_tests__test_id__print_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The model documents are read with
         * @description Owner and admins.
         */
        get: operations["read_settings_api_v1_ingest_settings_get"];
        /**
         * Choose the model documents are read with
         * @description Owner and admins. The model must be enabled, able to answer in the structured form and known to read pictures (`AI_MODEL_NO_VISION` otherwise). Send the `revision` as the ETag (`"rev-0"` when none was saved yet). `null` clears the choice.
         */
        put: operations["write_settings_api_v1_ingest_settings_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/extract": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Read a document's pages with AI (G-04)
         * @description Same visibility as the file. The pages are read one at a time by the model chosen in the uploads settings, in the background; each page reserves its cost against the person's AI budget first. Questions found appear as candidates, never as questions. Refused when no model is chosen (`INGEST_NO_MODEL`) or the file is not ready or is already being read (`INGEST_NOT_READY`).
         */
        post: operations["extract_file_api_v1_ingest_files__file_id__extract_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The readings of a document, newest first */
        get: operations["read_runs_api_v1_ingest_files__file_id__runs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/candidates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The questions found in a document (G-06)
         * @description Same visibility as the file, in page order.
         */
        get: operations["read_candidates_api_v1_ingest_files__file_id__candidates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One candidate */
        get: operations["read_candidate_api_v1_ingest_candidates__candidate_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/content": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Fix a candidate's question
         * @description Replace the editable content (what the model read stays in `raw`). The question checks run again and their findings come back. Send the `revision` as the ETag.
         */
        put: operations["edit_candidate_api_v1_ingest_candidates__candidate_id__content_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Create a question from a candidate
         * @description Makes a new **draft** question of the person's own, with the candidate's content, and remembers which page it came from. Needs the right to create questions. It does not submit or publish anything.
         */
        post: operations["accept_candidate_api_v1_ingest_candidates__candidate_id__accept_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/use-key": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Use the answer key's answer for this question (G-07)
         * @description Copies the matched key line's answer (and, with `include_solution`, its solution) into the candidate, after the same checks as a typed answer. Only for a candidate whose match is `MATCHED` or `CONFLICT` (then you choose the key over what the page printed), that is still open, and whose key line you may see. A key that numbers the options 1 to 4 is read as A to D. Send the `revision` as the ETag.
         */
        post: operations["use_key_api_v1_ingest_candidates__candidate_id__use_key_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/use-keys": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Use the key's answer wherever it is clear (G-07)
         * @description For the open questions of a document's newest reading: where the match is clear and the page printed no answer, copy the key's answer in. **`dry_run` is true unless you send false**, so the first call is a preview. Every question is listed, with the reason it was left when it was (a conflict, an unclear match, an answer the page already printed).
         */
        post: operations["use_keys_api_v1_ingest_files__file_id__use_keys_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/same-as": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * This is a question the bank already has
         * @description Nothing new is made; the candidate points at the existing question you can open.
         */
        post: operations["same_as_candidate_api_v1_ingest_candidates__candidate_id__same_as_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/reject": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Reject a candidate */
        post: operations["reject_candidate_api_v1_ingest_candidates__candidate_id__reject_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/candidates/{candidate_id}/duplicates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Questions the bank already has that read like this one (D-16)
         * @description Exact copies first, then near ones, among the questions the person can see.
         */
        get: operations["candidate_duplicates_api_v1_ingest_candidates__candidate_id__duplicates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/golden-sets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The golden sets */
        get: operations["list_sets_api_v1_ingest_golden_sets_get"];
        put?: never;
        /** Start a golden set */
        post: operations["create_set_api_v1_ingest_golden_sets_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/golden-sets/{set_id}/cases": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Add an accepted question to the key
         * @description Freezes the content the candidate was accepted with. Only an accepted candidate can be added (`GOLDEN_NOT_ACCEPTED`), once per set (`GOLDEN_CASE_EXISTS`).
         */
        post: operations["add_case_api_v1_ingest_golden_sets__set_id__cases_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/groups": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The papers and the files that belong to each (G-07)
         * @description Each group is one paper with its answer key and solutions, found from the titles the AI read on the pages and the role of each file (`PAPER`, `KEY`, `SOLUTIONS`, `MIXED`, `OTHER`), with the reason. Groups with at least one file you may see; a file you may not see is only counted. A file with no title on its pages is in no group. Newest first, at most 200.
         */
        get: operations["list_groups_api_v1_ingest_groups_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/files/{file_id}/group": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Put a file in a group, with a role (G-07)
         * @description Give `group_id` of one of your groups, or `new_group_label` to make a new group for the file (also the way to take a file out of a group). The choice is a person's and stays: the AI never moves a file a person has placed. Faculty can use only their own files and groups made of their own files.
         */
        put: operations["place_file_api_v1_ingest_files__file_id__group_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/ingest/groups/{group_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Rename a group */
        patch: operations["rename_group_api_v1_ingest_groups__group_id__patch"];
        trace?: never;
    };
    "/api/v1/storage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Space used by this coaching's uploads and pictures (G-10)
         * @description Owner and admins. Totals in bytes by kind, and the largest originals with how many questions were made from each. Sizes come from the database only. Pages made before sizes were kept are listed as `pages_not_counted` until an operator has measured them.
         */
        get: operations["read_storage_api_v1_storage_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/dataset-copies": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Every copy, newest first */
        get: operations["list_all_api_v1_platform_dataset_copies_get"];
        put?: never;
        /**
         * Ask to copy one coaching's published dataset into another (A-08)
         * @description Platform admin only. Nothing is copied yet: the source's Owner must approve, then the target's Owner must accept. One open copy per pair (`COPY_OPEN`).
         */
        post: operations["ask_copy_api_v1_platform_dataset_copies_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platform/dataset-copies/places": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The subjects and chapters a copy from this coaching can be limited to (M14-D6)
         * @description Platform admin only. Names and ids of the active syllabus; nothing else.
         */
        get: operations["source_places_api_v1_platform_dataset_copies_places_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dataset-copies": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Copies your coaching takes part in (Owner) */
        get: operations["list_mine_api_v1_dataset_copies_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dataset-copies/{copy_id}/approve": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Approve a copy of your coaching's dataset (source Owner)
         * @description Records the counts you saw. The target's Owner then accepts or declines.
         */
        post: operations["approve_copy_api_v1_dataset_copies__copy_id__approve_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dataset-copies/{copy_id}/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Accept a copied dataset into your coaching (target Owner)
         * @description Starts the copy in the background; every question arrives as a draft by you.
         */
        post: operations["accept_copy_api_v1_dataset_copies__copy_id__accept_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/dataset-copies/{copy_id}/decline": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Say no to a copy while it waits for you (either Owner)
         * @description The copy ends; a platform admin may ask again.
         */
        post: operations["decline_copy_api_v1_dataset_copies__copy_id__decline_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** AccountLinkOut */
        AccountLinkOut: {
            /**
             * Token
             * @description Shown only now. The web app turns it into `<app address>/activate#<token>` for an activation link, and `<app address>/activate#<token>.reset` for a password-reset link (the mark tells the page not to offer Google, which cannot use a reset link). Any earlier link of the same kind for this member stops working.
             */
            token: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
        };
        /** ActIn */
        ActIn: {
            /**
             * Organization Id
             * Format: uuid
             */
            organization_id: string;
        };
        /** ActivateIn */
        ActivateIn: {
            /**
             * Version Id
             * Format: uuid
             */
            version_id: string;
        };
        /** ActivationLink */
        ActivationLink: {
            /**
             * Token
             * @description Shown only now. The web app turns it into `<app address>/activate#<token>`.
             */
            token: string;
            /**
             * Expires At
             * Format: date-time
             */
            expires_at: string;
        };
        /** AddGlossaryEntry */
        AddGlossaryEntry: {
            /**
             * Language
             * @description The target language tag, e.g. `hi`.
             */
            language: string;
            /** Source Term */
            source_term: string;
            /** Target Term */
            target_term: string;
            /** Note */
            note?: string | null;
        };
        /** AdjustUsage */
        AdjustUsage: {
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /**
             * Amount Usd
             * @description US dollars to add (positive) or take off (negative) this month's usage.
             */
            amount_usd: number | string;
            /**
             * Note
             * @description Why, e.g. the invoice it follows.
             */
            note: string;
        };
        /** AnswerCheckOut */
        AnswerCheckOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /**
             * Outcome
             * @description `AGREES`, `DISAGREES` or `UNFINISHED` (a model failed).
             */
            outcome: string;
            /**
             * Key
             * @description The stored answer when it was checked.
             */
            key: {
                [key: string]: unknown;
            };
            /** Answers */
            answers: components["schemas"]["ModelAnswer"][];
            /**
             * Question Changed
             * @description The question was edited after this check.
             */
            question_changed: boolean;
            /** Resolved At */
            resolved_at: string | null;
            /** Resolution Note */
            resolution_note: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** AnswerChecksOut */
        AnswerChecksOut: {
            /** Data */
            data: components["schemas"]["AnswerCheckOut"][];
        };
        /** AnswerRulesOut */
        AnswerRulesOut: {
            /**
             * Revision
             * @description Also the ETag; 0 until the coaching first saves.
             */
            revision: number;
            /**
             * Built In
             * @description The values used when nothing is changed.
             */
            built_in: {
                [key: string]: number | string;
            };
            /**
             * Bounds
             * @description The widest range each setting may take.
             */
            bounds: {
                [key: string]: components["schemas"]["SettingBounds"];
            };
            /**
             * Defaults
             * @description What this coaching changed.
             */
            defaults: {
                [key: string]: number | string;
            };
            /**
             * Exams
             * @description What it changed for particular exams.
             */
            exams: components["schemas"]["ExamLimits"][];
        };
        /** AppliedOut */
        AppliedOut: {
            /** Item No */
            item_no: number;
            /**
             * Status
             * @description `OUT_OF_DATE`: the question changed since the variants were made, ask again.
             * @enum {string}
             */
            status: "APPLIED" | "OUT_OF_DATE" | "NEEDS_REVIEW" | "NOT_PROPOSED";
            /**
             * Question Id
             * @description The draft made (yours, private until submitted).
             */
            question_id: string | null;
            /** Code */
            code: string | null;
        };
        /** AppliedVariantsOut */
        AppliedVariantsOut: {
            /** Results */
            results: components["schemas"]["AppliedOut"][];
            request: components["schemas"]["VariantRequestOut"];
        };
        /** ApplyVariants */
        ApplyVariants: {
            /**
             * Items
             * @description The variants to keep.
             */
            items: number[];
        };
        /** AskCopy */
        AskCopy: {
            /**
             * Source Organization Id
             * Format: uuid
             */
            source_organization_id: string;
            /**
             * Target Organization Id
             * Format: uuid
             */
            target_organization_id: string;
            scope?: components["schemas"]["CopyScopeIn"];
        };
        /**
         * AssetOut
         * @description A stored picture. Its bytes are read from ``/api/v1/assets/{id}/content``.
         */
        AssetOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @constant
             */
            kind: "IMAGE";
            /**
             * Content Type
             * @enum {string}
             */
            content_type: "image/png" | "image/jpeg" | "image/webp";
            /**
             * Width
             * @description Pixels, after the picture was cleaned and re-encoded
             */
            width: number;
            /** Height */
            height: number;
            /** Byte Size */
            byte_size: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** AuditActor */
        AuditActor: {
            /** User Id */
            user_id: string | null;
            /**
             * Display Name
             * @description Null when the person is not visible here, e.g. a platform admin.
             */
            display_name: string | null;
            /**
             * Is Platform Admin
             * @description The change was made with platform authority.
             */
            is_platform_admin: boolean;
        };
        /** AuditEventOut */
        AuditEventOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Action
             * @example USER_SIGNED_OUT
             */
            action: string;
            /** Entity Type */
            entity_type: string;
            /** Entity Id */
            entity_id: string | null;
            actor: components["schemas"]["AuditActor"];
            /** Before */
            before: {
                [key: string]: unknown;
            } | null;
            /** After */
            after: {
                [key: string]: unknown;
            } | null;
            /** Request Id */
            request_id: string | null;
        };
        /** AuditEventPage */
        AuditEventPage: {
            /** Data */
            data: components["schemas"]["AuditEventOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** AuthMethods */
        AuthMethods: {
            /**
             * Password
             * @description Sign-in with email and password is always available.
             */
            password: boolean;
            /**
             * Google
             * @description Google sign-in is set up on this server; show its button.
             */
            google: boolean;
        };
        /** BackfillOut */
        BackfillOut: {
            /**
             * Total
             * @description Questions that can be prepared.
             */
            total: number;
            /**
             * Ready
             * @description Already prepared with the chosen model.
             */
            ready: number;
            /**
             * Due
             * @description Still to prepare.
             */
            due: number;
            /**
             * Estimate Usd
             * @description The most preparing them could cost, US dollars; null if the price is unknown.
             */
            estimate_usd: string | null;
            /**
             * Started
             * @description False for a dry run, or when nothing is due.
             */
            started: boolean;
        };
        /** BankFlag */
        BankFlag: {
            /** Name */
            name: string;
            /**
             * Blocking
             * @description An open blocking flag stops the question being published.
             */
            blocking: boolean;
        };
        /** BankFlagCount */
        BankFlagCount: {
            /** Name */
            name: string;
            /**
             * Questions
             * @description Questions in the live bank you see with this flag.
             */
            questions: number;
            /**
             * Blocking
             * @description Of those, how many it blocks.
             */
            blocking: number;
        };
        /** BankFlags */
        BankFlags: {
            /** Data */
            data: components["schemas"]["BankFlagCount"][];
        };
        /**
         * BankItem
         * @description One question as the bank shows it: the version everyone reads (the published one if there is
         *     one), with its labels. Open the question itself for the text.
         */
        BankItem: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /**
             * Author Id
             * Format: uuid
             * @description Whoever started the question.
             */
            author_id: string;
            /**
             * State
             * @description The workflow state of the version shown.
             */
            state: string;
            /**
             * Version Number
             * @description 2 or more once a correction has been published.
             */
            version_number: number;
            /** Archived */
            archived: boolean;
            /**
             * Has Published
             * @description Whether a version has been published.
             */
            has_published: boolean;
            /**
             * Has Open Correction
             * @description A correction of the published version is being worked on.
             */
            has_open_correction: boolean;
            /** Question Type */
            question_type: string | null;
            /** Language */
            language: string | null;
            /** Class Id */
            class_id: string | null;
            /**
             * Subject Id
             * @description Look the name up in the coaching's syllabus.
             */
            subject_id: string | null;
            /** Chapter Id */
            chapter_id: string | null;
            /** Topic Id */
            topic_id: string | null;
            /** Primary Concept Id */
            primary_concept_id: string | null;
            /**
             * Concept Ids
             * @description The main concept and the other concepts.
             */
            concept_ids: string[];
            /**
             * Difficulty
             * @description 1 to 10.
             */
            difficulty: number | null;
            /** Bloom Level */
            bloom_level: string | null;
            /**
             * Is Pyq
             * @description A past-year question.
             */
            is_pyq: boolean;
            /** Exam Id */
            exam_id: string | null;
            /** Exam Year */
            exam_year: number | null;
            /** Has Solution */
            has_solution: boolean;
            /** Has Video */
            has_video: boolean;
            /**
             * Option Count
             * @description Choice options.
             */
            option_count?: number | null;
            /**
             * Statement Count
             * @description Multiple statements.
             */
            statement_count?: number | null;
            /**
             * List Rows
             * @description Left matching items.
             */
            list_rows?: number | null;
            /**
             * List Cols
             * @description Right matching items.
             */
            list_cols?: number | null;
            /**
             * Has Picture
             * @description Any image block in this revision.
             * @default false
             */
            has_picture: boolean;
            /**
             * Char Count
             * @description Characters in the bank search text.
             * @default 0
             */
            char_count: number;
            /**
             * Origin
             * @default ORIGINAL
             */
            origin: string;
            /**
             * Family Size
             * @default 1
             */
            family_size: number;
            /**
             * Translation Count
             * @default 0
             */
            translation_count: number;
            /**
             * Variant Count
             * @default 0
             */
            variant_count: number;
            /**
             * Languages
             * @description Published family languages.
             */
            languages?: string[];
            /**
             * Flags
             * @description The question's flags, by name (M14 14j). Shown to admins and the Owner only; empty for everyone else.
             */
            flags?: components["schemas"]["BankFlag"][];
            /**
             * Preview
             * @description The beginning of the question's text (about 200 characters, plain text, with equations as their LaTeX). Empty until `qbank reindex-bank` has run once after 4f.
             */
            preview: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             * @description When the question last changed, as the bank shows it.
             */
            updated_at: string;
        };
        /** BankPage */
        BankPage: {
            /** Data */
            data: components["schemas"]["BankItem"][];
            page: components["schemas"]["PageInfo"];
            /**
             * Total
             * @description How many questions match the filters, not only the ones on this page. For a search (`q`) it is how many results are shown.
             */
            total: number;
            /**
             * Truncated
             * @description A search (`q`) matched more questions than it shows: narrow it with a more specific word or a filter. Always false for the plain list, which has pages.
             * @default false
             */
            truncated: boolean;
        };
        /** Blocker */
        Blocker: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
        };
        /** BloomLevelOut */
        BloomLevelOut: {
            /**
             * Key
             * @example APPLY
             */
            key: string;
            /** Label */
            label: string;
        };
        /** BudgetOut */
        BudgetOut: {
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Display Name */
            display_name: string | null;
            /** Monthly Inr */
            monthly_inr: string;
            /** Revision */
            revision: number;
        };
        /** BudgetsOut */
        BudgetsOut: {
            /** Data */
            data: components["schemas"]["BudgetOut"][];
        };
        /** BuildIn */
        BuildIn: {
            /** Name */
            name: string;
            /**
             * Per Type
             * @description How many of each question type, in paper order.
             */
            per_type: {
                [key: string]: number;
            };
            /** Subject Ids */
            subject_ids?: string[];
            /** Chapter Ids */
            chapter_ids?: string[];
            /** Difficulty Min */
            difficulty_min?: number | null;
            /** Difficulty Max */
            difficulty_max?: number | null;
            /** Language */
            language?: string | null;
            /**
             * Marks
             * @description Per type; the rest are +4 and -1.
             */
            marks?: {
                [key: string]: components["schemas"]["MarksIn"];
            };
            /** Total Minutes */
            total_minutes?: number | null;
            /**
             * Seed
             * @description The same seed gives the same paper.
             */
            seed?: number | null;
        };
        /** BulkActionIn */
        BulkActionIn: {
            /** Items */
            items: components["schemas"]["BulkItemIn"][];
        };
        /** BulkActionOut */
        BulkActionOut: {
            /** Dry Run */
            dry_run: boolean;
            /** Ok */
            ok: number;
            /** Skipped */
            skipped: number;
            /** Failed */
            failed: number;
            /**
             * Results
             * @description One per item, in the order sent
             */
            results: components["schemas"]["BulkItemOut"][];
        };
        /** BulkItemIn */
        BulkItemIn: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * If Match
             * @description The working revision's ETag (`rev-N`); submit needs it.
             */
            if_match?: string | null;
        };
        /** BulkItemOut */
        BulkItemOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            outcome: components["schemas"]["Outcome"];
            /**
             * Reason
             * @description The error code the single action would have given
             */
            reason: string | null;
            /** Message */
            message: string | null;
            /**
             * Etag
             * @description Submit only: the working copy looked at; send it as `if_match` to submit it.
             */
            etag: string | null;
        };
        /** BulkLabelsIn */
        BulkLabelsIn: {
            /** Items */
            items: components["schemas"]["BulkItemIn"][];
            labels: components["schemas"]["LabelPatchIn"];
        };
        /** CandidateDuplicateOut */
        CandidateDuplicateOut: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /** Exact */
            exact: boolean;
            /** Similarity Percent */
            similarity_percent: number;
            /** Preview */
            preview: string;
        };
        /** CandidateDuplicatesOut */
        CandidateDuplicatesOut: {
            /** Data */
            data: components["schemas"]["CandidateDuplicateOut"][];
        };
        /** CandidateOut */
        CandidateOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * File Id
             * Format: uuid
             */
            file_id: string;
            /**
             * Run Id
             * Format: uuid
             */
            run_id: string;
            /** Page No */
            page_no: number;
            /** Ordinal */
            ordinal: number;
            /**
             * Region
             * @description The question's box on the page as fractions of its width and height.
             */
            region: {
                [key: string]: number;
            } | null;
            /**
             * Content
             * @description What a person edits: the question as the editor stores it.
             */
            content: {
                [key: string]: unknown;
            };
            /**
             * Raw
             * @description What the model read, exactly; never changed.
             */
            raw: {
                [key: string]: unknown;
            };
            /**
             * Findings
             * @description What the question checks say is wrong or missing (path, code, level, message).
             */
            findings: {
                [key: string]: string;
            }[];
            /**
             * Confidence
             * @enum {string}
             */
            confidence: "HIGH" | "MEDIUM" | "LOW";
            /**
             * Warnings
             * @description `HANDWRITTEN`, `LOW_CONFIDENCE`, `ANSWER_NOT_READ`, `OVERPRECISE_ANSWER`.
             */
            warnings: string[];
            /**
             * State
             * @enum {string}
             */
            state: "NEW" | "ACCEPTED" | "REJECTED" | "DUPLICATE";
            /**
             * Question Id
             * @description The question made, or the one it is the same as.
             */
            question_id: string | null;
            /** Reject Reason */
            reject_reason: string | null;
            /**
             * Revision
             * @description Send as the ETag to change the content.
             */
            revision: number;
            /**
             * Printed Number
             * @description The number the page printed beside the question, as text.
             */
            printed_number: string | null;
            /**
             * Section
             * @description The section or subject heading it sat under.
             */
            section: string | null;
            /**
             * Pairing
             * @description How it matched a line of the paper's answer key or solutions: `MATCHED`, or `CONFLICT` (the key disagrees with itself or with the page), `AMBIGUOUS` (the number is printed twice) or `NONE`. A suggestion only: nothing is written into the question.
             * @enum {string}
             */
            pairing: "NONE" | "MATCHED" | "CONFLICT" | "AMBIGUOUS";
            /**
             * Pairing Note
             * @description Why, in a sentence, when it is not a clean match.
             */
            pairing_note: string | null;
            /** @description The key line it matched, with where it was read. */
            key: components["schemas"]["KeyLineOut"] | null;
        };
        /** CandidatesOut */
        CandidatesOut: {
            /** Data */
            data: components["schemas"]["CandidateOut"][];
        };
        /** ChangeGlossaryEntry */
        ChangeGlossaryEntry: {
            /** Source Term */
            source_term: string;
            /** Target Term */
            target_term: string;
            /** Note */
            note?: string | null;
        };
        /** ChangeOut */
        ChangeOut: {
            op: components["schemas"]["Op"];
            /**
             * Path
             * @description Where in the content: object keys and list positions, e.g. `["options", 2, "content", 0, "text"]`. Positions count as the changes are applied in the order listed.
             */
            path: (string | number)[];
            /**
             * Before
             * @description The old value (`remove` and `replace`).
             */
            before?: unknown;
            /**
             * After
             * @description The new value (`add` and `replace`).
             */
            after?: unknown;
            /**
             * Segments
             * @description For a changed text: its words, each `equal`, `insert` or `delete`. Show them as text with marks; never as HTML.
             */
            segments?: components["schemas"]["SegmentOut"][] | null;
        };
        /** ChangeRole */
        ChangeRole: {
            /**
             * Expected Role
             * @description The role the screen showed. If they have another role now, nothing changes.
             * @enum {string}
             */
            expected_role: "OWNER" | "ADMIN" | "FACULTY";
            /**
             * New Role
             * @description Faculty to admin promotes; admin to faculty demotes (and clears grants).
             * @enum {string}
             */
            new_role: "ADMIN" | "FACULTY";
        };
        /** CheckRequest */
        CheckRequest: {
            /**
             * Model Ids
             * @description Two different enabled models.
             */
            model_ids: [
                string,
                string
            ];
        };
        /** ChosenIn */
        ChosenIn: {
            /** Group */
            group: number;
            /** Row */
            row: number;
            /**
             * Master Id
             * Format: uuid
             */
            master_id: string;
        };
        /** ConceptCount */
        ConceptCount: {
            /**
             * Concept Id
             * Format: uuid
             */
            concept_id: string;
            /** Questions */
            questions: number;
        };
        /** ConceptCounts */
        ConceptCounts: {
            /**
             * Subject Id
             * Format: uuid
             */
            subject_id: string;
            /**
             * Data
             * @description Only concepts that have at least one question you may see. A concept merged into another is counted under that one, and a question is counted once.
             */
            data: components["schemas"]["ConceptCount"][];
        };
        /** ConceptOut */
        ConceptOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Subject Id
             * Format: uuid
             */
            subject_id: string;
            /** Name */
            name: string;
            /** Labels */
            labels: {
                [key: string]: string;
            };
            /**
             * Aliases
             * @description In alphabetical order.
             */
            aliases: string[];
            /**
             * State
             * @description DEPRECATED concepts cannot be chosen for new questions. A concept that was merged into another also reads DEPRECATED here; `merged_into_id` tells them apart.
             * @enum {string}
             */
            state: "ACTIVE" | "DEPRECATED";
            /**
             * Merged Into Id
             * @description Set only for a concept merged into another: use that one instead. Null for every other concept.
             */
            merged_into_id: string | null;
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** ConceptPage */
        ConceptPage: {
            /** Data */
            data: components["schemas"]["ConceptOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** ConceptRef */
        ConceptRef: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /**
             * Subject Id
             * Format: uuid
             */
            subject_id: string;
            /**
             * State
             * @description DEPRECATED concepts keep their links, shown greyed.
             * @enum {string}
             */
            state: "ACTIVE" | "DEPRECATED";
        };
        /** ConfirmEnrolmentRequest */
        ConfirmEnrolmentRequest: {
            /**
             * Code
             * @description The first 6-digit code.
             */
            code: string;
        };
        /**
         * CopyScopeIn
         * @description What the copy takes (M14-D6). An empty list means every subject, chapter or type.
         */
        CopyScopeIn: {
            /** Subject Ids */
            subject_ids?: string[];
            /** Chapter Ids */
            chapter_ids?: string[];
            /** Question Types */
            question_types?: string[];
            /**
             * With Solutions
             * @default true
             */
            with_solutions: boolean;
        };
        /** CoverageCell */
        CoverageCell: {
            /**
             * Concept Id
             * Format: uuid
             */
            concept_id: string;
            /** Difficulty */
            difficulty: number | null;
            /** Question Type */
            question_type: string | null;
            /** Questions */
            questions: number;
        };
        /** CoverageConcept */
        CoverageConcept: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
        };
        /** CoverageOut */
        CoverageOut: {
            /**
             * Concepts
             * @description Every active concept of the subject, by name, with or without questions.
             */
            concepts: components["schemas"]["CoverageConcept"][];
            /**
             * Cells
             * @description Only the combinations that have questions.
             */
            cells: components["schemas"]["CoverageCell"][];
            /**
             * Language
             * @description The one language counted.
             */
            language: string | null;
            /** Languages */
            languages: string[];
        };
        /** CreateConcept */
        CreateConcept: {
            /**
             * Subject Id
             * Format: uuid
             * @description The subject this concept belongs to; it never changes.
             */
            subject_id: string;
            /**
             * Name
             * @description The English name.
             * @example Newton's second law
             */
            name: string;
            /** Labels */
            labels?: {
                [key: string]: string;
            };
            /**
             * Aliases
             * @example [
             *       "Newton's 2nd law"
             *     ]
             */
            aliases?: string[];
        };
        /** CreateExam */
        CreateExam: {
            /**
             * Name
             * @example JEE Main
             */
            name: string;
            /**
             * Short Code
             * @example JEEM
             */
            short_code?: string | null;
        };
        /** CreateLink */
        CreateLink: {
            /**
             * Prerequisite Id
             * Format: uuid
             * @description The concept to learn first.
             */
            prerequisite_id: string;
            /**
             * Dependent Id
             * Format: uuid
             * @description The concept that needs it.
             */
            dependent_id: string;
            /**
             * Reason
             * @description Why, in one line (optional).
             * @default
             */
            reason: string;
        };
        /** CreateNode */
        CreateNode: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "CLASS" | "SUBJECT" | "CHAPTER" | "TOPIC" | "SUBTOPIC";
            /**
             * Parent Id
             * @description The item it sits under (a subject sits under a class). None for a class.
             */
            parent_id?: string | null;
            /**
             * Name
             * @description The English name.
             * @example Kinematics
             */
            name: string;
            /** Labels */
            labels?: {
                [key: string]: string;
            };
            /**
             * Sort Order
             * @description Smaller comes first.
             * @default 0
             */
            sort_order: number;
        };
        /** CreateOrganization */
        CreateOrganization: {
            /**
             * Display Name
             * @example Sharma Classes
             */
            display_name: string;
            /**
             * Timezone
             * @default Asia/Kolkata
             */
            timezone: string;
            owner: components["schemas"]["NewOwner"];
        };
        /** CreatePassage */
        CreatePassage: {
            /**
             * Content
             * @description The passage's content (schema version 1: a `title` and a `body` of content blocks). Leave it out to start an empty passage.
             */
            content?: {
                [key: string]: unknown;
            } | null;
        };
        /** CreateQuestion */
        CreateQuestion: {
            /**
             * Content
             * @description The question's content (schema version 1). It may be incomplete: a draft with gaps is saved and the response lists what is missing.
             */
            content: {
                [key: string]: unknown;
            };
        };
        /** CreateSource */
        CreateSource: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "BOOK" | "MODULE" | "TEST_SERIES" | "PYQ_PAPER" | "OTHER";
            /**
             * Name
             * @example HC Verma, Concepts of Physics
             */
            name: string;
        };
        /** CreatedOrganization */
        CreatedOrganization: {
            organization: components["schemas"]["OrganizationOut"];
            owner: components["schemas"]["InvitedOwner"];
            /** @description A new activation link for the Owner. Null only when a retried request finds that the Owner has already activated their account. */
            activation: components["schemas"]["ActivationLink"] | null;
        };
        /** DatasetCopyList */
        DatasetCopyList: {
            /** Data */
            data: components["schemas"]["DatasetCopyOut"][];
        };
        /** DatasetCopyOut */
        DatasetCopyOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * State
             * @enum {string}
             */
            state: "REQUESTED" | "APPROVED" | "ACCEPTED" | "RUNNING" | "DONE" | "FAILED" | "DECLINED";
            /**
             * Your Side
             * @description Your coaching's part in the copy; empty for a platform admin.
             */
            your_side: ("source" | "target") | null;
            /**
             * Source Name
             * @description Shown to the platform admin and the source only, never to the target.
             */
            source_name: string | null;
            /** Target Name */
            target_name: string;
            /**
             * Counts
             * @description What the copy brings: counted now for the source's Owner while it waits for their approval, and kept as they saw it once they approve.
             */
            counts: {
                [key: string]: number;
            } | null;
            scope: components["schemas"]["CopyScopeIn"];
            /** Not Copied */
            not_copied: string[];
            /** Result */
            result: {
                [key: string]: unknown;
            } | null;
            /** Failure */
            failure: string | null;
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Approved At */
            approved_at: string | null;
            /** Accepted At */
            accepted_at: string | null;
            /** Finished At */
            finished_at: string | null;
        };
        /** DecideDuplicate */
        DecideDuplicate: {
            /**
             * Other Question Id
             * Format: uuid
             */
            other_question_id: string;
            /**
             * Decision
             * @description `DUPLICATE_OF`: this question copies the other one (archive this one; nothing is merged). `NOT_DUPLICATE`: they only look alike.
             * @enum {string}
             */
            decision: "NOT_DUPLICATE" | "DUPLICATE_OF";
            /**
             * Note
             * @description Why, in a few words.
             */
            note: string;
        };
        /** DecisionOut */
        DecisionOut: {
            /**
             * Other Question Id
             * Format: uuid
             */
            other_question_id: string;
            /**
             * Decision
             * @enum {string}
             */
            decision: "NOT_DUPLICATE" | "DUPLICATE_OF";
            /** Note */
            note: string;
            /**
             * Decided By
             * Format: uuid
             */
            decided_by: string;
            /**
             * Decided At
             * Format: date-time
             */
            decided_at: string;
        };
        /** DeleteByFilterIn */
        DeleteByFilterIn: {
            /**
             * Key
             * @description The extra to remove, for example `flag.tags_unreviewed`
             */
            key: string;
            /**
             * Extra
             * @description `key:value` filters
             */
            extra?: string[];
            /** Has Extra */
            has_extra?: string[];
            /** Flag */
            flag?: string[];
            /** No Flag */
            no_flag?: string[];
            /**
             * Dry Run
             * @description Only count; change nothing. Send `false` with `confirm_count`
             * @default true
             */
            dry_run: boolean;
            /**
             * Confirm Count
             * @description The count a dry run gave, repeated to go ahead
             */
            confirm_count?: number | null;
        };
        /** DeleteByFilterOut */
        DeleteByFilterOut: {
            /** Key */
            key: string;
            /**
             * Count
             * @description Questions that matched and had the key
             */
            count: number;
            /**
             * Sample
             * @description Codes of up to 5 of them
             */
            sample: string[];
            /** Deleted */
            deleted: boolean;
        };
        /** DiffOut */
        DiffOut: {
            from_revision: components["schemas"]["DiffRevision"];
            to_revision: components["schemas"]["DiffRevision"];
            /** Identical */
            identical: boolean;
            /**
             * Changes
             * @description What turns the first text into the second. Equations, pictures, tables and lists count as single items: a changed one is replaced as a whole.
             */
            changes: components["schemas"]["ChangeOut"][];
        };
        /** DiffRevision */
        DiffRevision: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Version Number */
            version_number: number;
            /**
             * Number
             * @description Counts up within the version.
             */
            number: number;
            /**
             * Frozen At
             * @description Empty for the text still being edited.
             */
            frozen_at: string | null;
        };
        /** DifficultyLevelOut */
        DifficultyLevelOut: {
            /** Level */
            level: number;
            /** Meaning */
            meaning: string;
        };
        /** DrawOut */
        DrawOut: {
            /** Seed */
            seed: number;
            /** Picks */
            picks: components["schemas"]["PickOut"][];
        };
        /** DuplicateOut */
        DuplicateOut: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /**
             * State
             * @description The workflow state of the version the bank shows.
             */
            state: string;
            /**
             * Match
             * @description `EXACT`: the same format, stem, options and answer (case and spacing of the prose aside; equations as written). `NEAR`: very similar text.
             * @enum {string}
             */
            match: "EXACT" | "NEAR";
            /**
             * Similarity Percent
             * @description How alike the two texts are.
             */
            similarity_percent: number;
            /**
             * Preview
             * @description The beginning of the other question's stem (plain text).
             */
            preview: string;
            /** @description The newest decision about this pair, for the text as it is now. */
            decision: components["schemas"]["DecisionOut"] | null;
        };
        /** DuplicatesOut */
        DuplicatesOut: {
            /**
             * Checked Revision Id
             * Format: uuid
             * @description The text that was checked: the one under review or published, else the working copy of a draft.
             */
            checked_revision_id: string;
            /** Version Number */
            version_number: number;
            /**
             * Data
             * @description Exact matches first, then near ones, closest first.
             */
            data: components["schemas"]["DuplicateOut"][];
            /**
             * Qc Blocked By
             * @description What stops Pass QC now: exact matches in the shared bank with no `NOT_DUPLICATE` decision, and questions this one was marked a duplicate of.
             */
            qc_blocked_by: components["schemas"]["Blocker"][];
        };
        /** EditCandidate */
        EditCandidate: {
            /** Content */
            content: {
                [key: string]: unknown;
            };
        };
        /** EmbeddingOut */
        EmbeddingOut: {
            /** Enabled */
            enabled: boolean;
            model: components["schemas"]["ModelRef"] | null;
            /**
             * Monthly Cap Usd
             * @description The most embedding may cost in a month, US dollars.
             */
            monthly_cap_usd: string;
            /**
             * Charged To
             * @description Name of the admin whose budget embedding uses.
             */
            charged_to: string | null;
            /**
             * Problem
             * @description Why nothing could be embedded today, or null: `NO_KEY` (no OpenAI or Google key for it), `MODEL_UNAVAILABLE`, `MODEL_DISABLED`, `MODEL_NOT_EMBEDDING`.
             */
            problem: string | null;
            /**
             * Total
             * @description Questions that can be prepared: not archived, with text.
             */
            total: number;
            /**
             * Ready
             * @description Of those, prepared with the chosen model.
             */
            ready: number;
            /**
             * Preparing
             * @description A preparation of the whole bank is going now.
             */
            preparing: boolean;
            /**
             * Last Stop
             * @description Why the last preparation stopped early, or null: `CANCELLED`, `EMBEDDING_CAP_REACHED`, `AI_BUDGET_EXCEEDED`, `AI_KEY_MISSING`, a provider's refusal.
             */
            last_stop: string | null;
            /** Revision */
            revision: number;
        };
        /** EmbeddingsDeleted */
        EmbeddingsDeleted: {
            /**
             * Deleted
             * @description How many questions' vectors were removed.
             */
            deleted: number;
        };
        /** EnrolmentStart */
        EnrolmentStart: {
            /**
             * Secret
             * @description The secret as text, for typing into an authenticator app.
             */
            secret: string;
            /**
             * Otpauth Uri
             * @description What the QR code carries.
             */
            otpauth_uri: string;
            /**
             * Qr Png Base64
             * @description The QR code as a PNG picture, base64.
             */
            qr_png_base64: string;
        };
        /** ErrorField */
        ErrorField: {
            /** Path */
            path: string;
            /** Code */
            code: string;
        };
        /** ErrorInfo */
        ErrorInfo: {
            /** Code */
            code: string;
            /** Message */
            message: string;
            /** Request Id */
            request_id: string | null;
            /** Fields */
            fields: components["schemas"]["ErrorField"][];
            /** Details */
            details: {
                [key: string]: unknown;
            };
        };
        /**
         * ErrorResponse
         * @description The one error envelope every API error uses (style guide §5); documented in OpenAPI.
         */
        ErrorResponse: {
            error: components["schemas"]["ErrorInfo"];
        };
        /** ExamLimits */
        ExamLimits: {
            /**
             * Exam Id
             * Format: uuid
             */
            exam_id: string;
            /** Values */
            values: {
                [key: string]: number | string;
            };
        };
        /** ExamOut */
        ExamOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Short Code */
            short_code: string | null;
            /**
             * State
             * @description DEPRECATED exams cannot be chosen for new questions.
             * @enum {string}
             */
            state: "ACTIVE" | "DEPRECATED";
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** ExamPage */
        ExamPage: {
            /** Data */
            data: components["schemas"]["ExamOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** ExportIn */
        ExportIn: {
            /**
             * Question Ids
             * @description In this order.
             */
            question_ids: string[];
        };
        /** ExtraIn */
        ExtraIn: {
            /**
             * Value
             * @description The new value; `null` is refused, use DELETE to remove a note
             */
            value: unknown;
        };
        /** ExtraOut */
        ExtraOut: {
            /** Key */
            key: string;
            /**
             * Value
             * @description JSON: its shape depends on the key (registered label, flag or note)
             */
            value: unknown;
            /**
             * Source
             * @description `PERSON`, `LOADER` or `AI`
             */
            source: string;
            /** Batch Id */
            batch_id?: string | null;
            /** Set By */
            set_by?: string | null;
            /**
             * Set At
             * Format: date-time
             */
            set_at: string;
        };
        /** ExtrasOut */
        ExtrasOut: {
            /** Data */
            data: components["schemas"]["ExtraOut"][];
        };
        /** FamilyMember */
        FamilyMember: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Code */
            code: string;
            /** Origin */
            origin: string;
            /** Language */
            language: string | null;
            /** State */
            state: string;
            /** Source Id */
            source_id: string | null;
        };
        /** FamilyOut */
        FamilyOut: {
            /** Members */
            members: components["schemas"]["FamilyMember"][];
            /** Truncated */
            truncated: boolean;
        };
        /** FeatureFlagsOut */
        FeatureFlagsOut: {
            /**
             * Enabled
             * @description Names of the features switched on in this deployment, sorted. Not listed: off.
             */
            enabled: string[];
        };
        /** FindingCounts */
        FindingCounts: {
            /** Error */
            error: number;
            /** Incomplete */
            incomplete: number;
            /** Warning */
            warning: number;
        };
        /** FindingOut */
        FindingOut: {
            /**
             * Path
             * @description Which field, like `options[2].content[0].text`.
             * @example answer
             */
            path: string;
            /**
             * Code
             * @description Stable code to branch on, never the message.
             */
            code: string;
            level: components["schemas"]["Level"];
            /**
             * Message
             * @description Plain words for the author; the wording may change.
             */
            message: string;
        };
        /** GenerateIn */
        GenerateIn: {
            /** Count */
            count: number;
            /**
             * Seed
             * @description The same seed gives the same versions.
             */
            seed: number;
            /**
             * Create
             * @description Make drafts; otherwise only preview.
             * @default false
             */
            create: boolean;
        };
        /** GlossaryEntryOut */
        GlossaryEntryOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Language */
            language: string;
            /** Source Term */
            source_term: string;
            /** Target Term */
            target_term: string;
            /** Note */
            note: string | null;
            /**
             * Revision
             * @description Send as the ETag to change or remove the entry.
             */
            revision: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** GlossaryOut */
        GlossaryOut: {
            /** Data */
            data: components["schemas"]["GlossaryEntryOut"][];
        };
        /** GoldenCaseIn */
        GoldenCaseIn: {
            /**
             * Candidate Id
             * Format: uuid
             * @description A candidate that was accepted.
             */
            candidate_id: string;
        };
        /** GoldenCaseOut */
        GoldenCaseOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Set Id
             * Format: uuid
             */
            set_id: string;
            /**
             * File Id
             * Format: uuid
             */
            file_id: string;
            /** Page No */
            page_no: number;
            /**
             * Candidate Id
             * Format: uuid
             */
            candidate_id: string;
        };
        /** GoldenSetIn */
        GoldenSetIn: {
            /** Name */
            name: string;
            /**
             * Kind
             * @description What the pages are: the report is given per kind, so handwriting is never averaged with printed papers.
             * @default PRINTED
             * @enum {string}
             */
            kind: "PRINTED" | "SCANNED" | "PHOTO" | "HANDWRITTEN" | "OTHER";
        };
        /** GoldenSetOut */
        GoldenSetOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "PRINTED" | "SCANNED" | "PHOTO" | "HANDWRITTEN" | "OTHER";
            /**
             * Cases
             * @description How many questions are in the key.
             */
            cases: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** GoldenSetsOut */
        GoldenSetsOut: {
            /** Data */
            data: components["schemas"]["GoldenSetOut"][];
        };
        /** GoogleActivationStartRequest */
        GoogleActivationStartRequest: {
            /**
             * Return Origin
             * @description The web address the person is on; must be one of ALLOWED_ORIGINS.
             * @example http://localhost:3000
             */
            return_origin: string;
            /**
             * Link Token
             * @description The part after # in the activation link.
             */
            link_token: string;
        };
        /** GoogleLinkStartRequest */
        GoogleLinkStartRequest: {
            /**
             * Return Origin
             * @description The web address the person is on; must be one of ALLOWED_ORIGINS.
             * @example http://localhost:3000
             */
            return_origin: string;
            /**
             * Password
             * @description The account's current password: a session alone never links Google.
             */
            password: string;
        };
        /** GoogleStartRequest */
        GoogleStartRequest: {
            /**
             * Purpose
             * @description What the person is doing at Google.
             * @constant
             */
            purpose: "SIGN_IN";
            /**
             * Return Origin
             * @description The web address the person is on; must be one of ALLOWED_ORIGINS.
             * @example http://localhost:3000
             */
            return_origin: string;
        };
        /** GoogleStartResponse */
        GoogleStartResponse: {
            /**
             * Authorization Url
             * @description Send the person's browser here.
             */
            authorization_url: string;
        };
        /** GoogleStatus */
        GoogleStatus: {
            /** Linked */
            linked: boolean;
            /**
             * Email
             * @description The Google account's email when it was linked.
             */
            email: string | null;
        };
        /**
         * Grant
         * @description Extra rights for faculty. Owner and admins hold all of them implicitly.
         * @enum {string}
         */
        Grant: "QC" | "APPROVE" | "PUBLISH" | "EDIT_OTHERS" | "MANAGE_AI_PROMPTS";
        /** GroupFileOut */
        GroupFileOut: {
            /**
             * File Id
             * Format: uuid
             */
            file_id: string;
            /** File Name */
            file_name: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "PDF" | "DOCX" | "JPEG" | "PNG" | "WEBP" | "HEIC";
            /**
             * State
             * @enum {string}
             */
            state: "UPLOADED" | "RENDERING" | "READY" | "EXTRACTING" | "DONE" | "PARTIAL" | "FAILED" | "CANCELLED";
            /**
             * Uploaded By
             * Format: uuid
             */
            uploaded_by: string;
            /**
             * Role
             * @description What the file is in this paper: its questions, its answer key, its solutions, a mix, or something else.
             * @enum {string}
             */
            role: "PAPER" | "KEY" | "SOLUTIONS" | "MIXED" | "OTHER";
            /**
             * Source
             * @description Who decided the place: the AI from what the pages say, or a person (final).
             * @enum {string}
             */
            source: "AI" | "PERSON";
            /**
             * Evidence
             * @description Why, in a sentence: what the pages were.
             */
            evidence: string | null;
        };
        /** GroupIn */
        GroupIn: {
            /**
             * Subject Ids
             * @description One subject, for one class or both.
             */
            subject_ids: string[];
            /**
             * Chapter Ids
             * @description None: the full syllabus.
             */
            chapter_ids?: string[];
            /**
             * Chapter Counts
             * @description Numbers typed for some chapters; the others share the rest.
             */
            chapter_counts?: {
                [key: string]: number;
            };
        };
        /** GroupOut */
        GroupOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Label */
            label: string;
            /**
             * Source
             * @enum {string}
             */
            source: "AI" | "PERSON";
            /**
             * Files
             * @description The files of this group that you may see.
             */
            files: components["schemas"]["GroupFileOut"][];
            /**
             * Hidden Files
             * @description How many more files the group holds that you may not see (never named).
             */
            hidden_files: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** @description How the paper's questions matched the key, over the files you may see. */
            pairing: components["schemas"]["PairingSummaryOut"];
        };
        /** GroupsOut */
        GroupsOut: {
            /** Data */
            data: components["schemas"]["GroupOut"][];
        };
        /** HistoryEntry */
        HistoryEntry: {
            /** @description What happened: the start of the question, a saved checkpoint, a review step, the start of a correction, archive or restore. */
            kind: components["schemas"]["HistoryKind"];
            /**
             * At
             * Format: date-time
             */
            at: string;
            /**
             * Actor Id
             * @description Who did it.
             */
            actor_id: string | null;
            /**
             * Version Number
             * @description The version it belongs to (1, or 2 and up for a correction); empty for archive and restore, which concern the whole question.
             */
            version_number: number | null;
            /**
             * Revision Id
             * @description The saved text the entry is about; pass it to the diff route to compare it with another.
             */
            revision_id: string | null;
            /**
             * Reasons
             * @description For a return: the reason codes chosen.
             */
            reasons: string[];
            /**
             * Note
             * @description For a return: the reviewer's note.
             */
            note: string | null;
        };
        /**
         * HistoryKind
         * @description What happened. The first and the last two are not review steps; the rest are the ``Step``
         *     names of the workflow, so a step added there is added here on purpose.
         * @enum {string}
         */
        HistoryKind: "CREATED" | "CHECKPOINT" | "SUBMIT" | "RETURN" | "PASS_QC" | "APPROVE" | "PUBLISH" | "WITHDRAW" | "START_CORRECTION" | "ARCHIVED" | "RESTORED";
        /** HistoryOut */
        HistoryOut: {
            /**
             * Data
             * @description Oldest first.
             */
            data: components["schemas"]["HistoryEntry"][];
        };
        /** ImportCounts */
        ImportCounts: {
            /**
             * New
             * @description Rows that would add something.
             */
            new: number;
            /**
             * Changed
             * @description Rows that would fill in or change something that exists.
             */
            changed: number;
            /**
             * Unchanged
             * @description Rows that match what is already there.
             */
            unchanged: number;
            /**
             * Error
             * @description Rows that cannot be imported. Any of these blocks applying.
             */
            error: number;
        };
        /** ImportOut */
        ImportOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** File Name */
            file_name: string;
            /**
             * State
             * @enum {string}
             */
            state: "PREVIEWED" | "APPLIED";
            counts: components["schemas"]["ImportCounts"];
            /**
             * Can Apply
             * @description True when no row is an error and something would be added or changed.
             */
            can_apply: boolean;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Applied At */
            applied_at: string | null;
        };
        /** ImportRowOut */
        ImportRowOut: {
            /**
             * Number
             * @description The row's number in the file (the header is row 1).
             */
            number: number;
            /** Kind */
            kind: string;
            /** Path */
            path: string;
            /**
             * Status
             * @enum {string}
             */
            status: "NEW" | "CHANGED" | "UNCHANGED" | "ERROR";
            /**
             * Message
             * @description For an error: why, in plain words.
             */
            message: string | null;
            /** Sort Order */
            sort_order: number | null;
            /** Labels */
            labels: {
                [key: string]: string;
            };
            /** Aliases */
            aliases: string[];
        };
        /** ImportRowPage */
        ImportRowPage: {
            /** Data */
            data: components["schemas"]["ImportRowOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** IngestFileOut */
        IngestFileOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * File Name
             * @description A label only: what the file was called when it was sent.
             */
            file_name: string;
            /**
             * Kind
             * @description Decided from the file's first bytes, never from its name.
             * @enum {string}
             */
            kind: "PDF" | "DOCX" | "JPEG" | "PNG" | "WEBP" | "HEIC";
            /**
             * Legacy Word
             * @description True for an old Word `.doc` file; its `kind` reads `DOCX` (a Word document).
             */
            legacy_word: boolean;
            /** Byte Size */
            byte_size: number;
            /**
             * State
             * @description `UPLOADED` waiting to be read, `RENDERING` being turned into pages, `READY` pages made, `EXTRACTING` questions being read, then `DONE`, `PARTIAL` (some pages failed), `FAILED` or `CANCELLED`. A client must treat a state it does not know as in progress.
             * @enum {string}
             */
            state: "UPLOADED" | "RENDERING" | "READY" | "EXTRACTING" | "DONE" | "PARTIAL" | "FAILED" | "CANCELLED";
            /** Page Count */
            page_count: number | null;
            /**
             * Error Code
             * @description Why a file `FAILED`, as a code; null otherwise.
             */
            error_code: string | null;
            /**
             * Uploaded By
             * Format: uuid
             */
            uploaded_by: string;
            /**
             * Duplicate Of
             * @description Only on upload: an earlier file of this coaching with exactly the same bytes. The new upload is kept anyway.
             */
            duplicate_of?: string | null;
            /**
             * Purge Requested At
             * @description When an Owner or admin asked to delete the original for good (G-10). Null when nobody did. While `purged_at` is still null the deletion is in progress.
             */
            purge_requested_at?: string | null;
            /**
             * Purged At
             * @description When the original and its page pictures and text were deleted for good. The questions made from the file stay. Null when it has not been deleted.
             */
            purged_at?: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** IngestFilePage */
        IngestFilePage: {
            /** Data */
            data: components["schemas"]["IngestFileOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** IngestPageOut */
        IngestPageOut: {
            /** Page No */
            page_no: number;
            /**
             * State
             * @enum {string}
             */
            state: "READY" | "FAILED";
            /** Width */
            width: number | null;
            /** Height */
            height: number | null;
            /**
             * Has Picture
             * @description False for a page of a Word file: it has text only.
             */
            has_picture: boolean;
            /**
             * Text Chars
             * @description How much text the document itself carries on this page.
             */
            text_chars: number;
            /**
             * Text
             * @description That text, as text (never markup).
             */
            text: string | null;
            /**
             * Figures
             * @description Pictures found inside a Word page.
             */
            figures: number;
            /**
             * Warnings
             * @description For example `EQUATION_AS_TEXT`: check it by eye.
             */
            warnings: string[];
            /** Error Code */
            error_code: string | null;
        };
        /** IngestPagesOut */
        IngestPagesOut: {
            /** Data */
            data: components["schemas"]["IngestPageOut"][];
        };
        /** IngestRunsOut */
        IngestRunsOut: {
            /** Data */
            data: components["schemas"]["StartedRun"][];
        };
        /** IngestSettingsOut */
        IngestSettingsOut: {
            /**
             * Model Id
             * @description The model pages are read with; null until chosen.
             */
            model_id: string | null;
            /**
             * Revision
             * @description 0 until first saved. Send it as the ETag.
             */
            revision: number;
        };
        /** InviteMember */
        InviteMember: {
            /**
             * Email
             * Format: email
             */
            email: string;
            /** Display Name */
            display_name: string;
            /**
             * Role
             * @description The Owner is created with the coaching and changes only by a transfer.
             * @enum {string}
             */
            role: "ADMIN" | "FACULTY";
        };
        /** InvitedMember */
        InvitedMember: {
            member: components["schemas"]["MemberOut"];
            /** @description The invitee's activation link. Null only when a retried request finds that they have already activated their account. */
            activation: components["schemas"]["ActivationLink"] | null;
        };
        /** InvitedOwner */
        InvitedOwner: {
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /**
             * Membership Id
             * Format: uuid
             */
            membership_id: string;
            /** Display Name */
            display_name: string;
            /** Email */
            email: string;
        };
        /** KeyLineOut */
        KeyLineOut: {
            /**
             * Entry Id
             * Format: uuid
             */
            entry_id: string;
            /**
             * File Id
             * Format: uuid
             */
            file_id: string;
            /** File Name */
            file_name: string;
            /** Page No */
            page_no: number;
            /** Number */
            number: string;
            /** Section */
            section: string | null;
            /**
             * Answer Text
             * @description The answer as the key prints it.
             */
            answer_text: string | null;
            /** Solution Text */
            solution_text: string | null;
            /**
             * Confidence
             * @enum {string}
             */
            confidence: "HIGH" | "MEDIUM" | "LOW";
        };
        /** KeyUseOut */
        KeyUseOut: {
            /** Dry Run */
            dry_run: boolean;
            /** Applied */
            applied: number;
            /** Would Apply */
            would_apply: number;
            /** Skipped */
            skipped: number;
            /** Data */
            data: components["schemas"]["KeyUseResult"][];
        };
        /** KeyUseResult */
        KeyUseResult: {
            /**
             * Candidate Id
             * Format: uuid
             */
            candidate_id: string;
            /** Page No */
            page_no: number;
            /** Printed Number */
            printed_number: string | null;
            /**
             * Result
             * @enum {string}
             */
            result: "APPLIED" | "WOULD_APPLY" | "SKIPPED";
            /**
             * Reason
             * @description Why a question was left: `CONFLICT`, `AMBIGUOUS`, `NONE` (a person looks at these), `PAGE_HAS_ITS_OWN_ANSWER`, `KEY_NOT_VISIBLE`, `KEY_ANSWER_UNREADABLE`.
             */
            reason: string | null;
        };
        /** KeysOut */
        KeysOut: {
            /**
             * Encryption Ready
             * @description False when the server has no master encryption key: keys cannot be stored until whoever runs the server sets `AI_KEYS_MASTER_KEY`.
             */
            encryption_ready: boolean;
            /** Data */
            data: components["schemas"]["ProviderKeyOut"][];
        };
        /** LabelOut */
        LabelOut: {
            /** Key */
            key: string;
            /**
             * Kind
             * @description `INT`, `ENUM`, `TEXT` or `TAGS`
             */
            kind: string;
            /** Meaning */
            meaning: string;
            /**
             * Low
             * @description `INT`: the smallest whole number allowed
             */
            low?: number | null;
            /**
             * High
             * @description `INT`: the largest; `TEXT`: most characters; `TAGS`: most tags
             */
            high?: number | null;
            /**
             * Allowed
             * @description `ENUM`: the allowed values
             */
            allowed?: string[];
            /**
             * Copied
             * @description Travels with the question when it is copied
             */
            copied: boolean;
        };
        /**
         * LabelPatchIn
         * @description Only the labels sent are changed; `null` removes one.
         */
        LabelPatchIn: {
            /** Class Id */
            class_id?: string | null;
            /** Subject Id */
            subject_id?: string | null;
            /** Chapter Id */
            chapter_id?: string | null;
            /** Topic Id */
            topic_id?: string | null;
            /** Subtopic Id */
            subtopic_id?: string | null;
            /** Primary Concept Id */
            primary_concept_id?: string | null;
            /** Secondary Concept Ids */
            secondary_concept_ids?: string[] | null;
            /**
             * Secondary Concepts Mode
             * @default replace
             * @enum {string}
             */
            secondary_concepts_mode: "add" | "replace";
            /** Difficulty */
            difficulty?: number | null;
            /** Bloom Level */
            bloom_level?: ("REMEMBER" | "UNDERSTAND" | "APPLY" | "ANALYZE" | "EVALUATE" | "CREATE") | null;
            /** Is Pyq */
            is_pyq?: boolean | null;
            /** Exam Id */
            exam_id?: string | null;
            /** Exam Year */
            exam_year?: number | null;
            /** Exam Date */
            exam_date?: string | null;
            /** Exam Shift */
            exam_shift?: string | null;
            /** Paper Code */
            paper_code?: string | null;
            /** Source Id */
            source_id?: string | null;
            /** Source Note */
            source_note?: string | null;
        };
        /** LanguageOut */
        LanguageOut: {
            /**
             * Tag
             * @example hi
             */
            tag: string;
            /** English Name */
            english_name: string;
            /** Native Name */
            native_name: string;
        };
        /** LatexOut */
        LatexOut: {
            /** Latex */
            latex: string;
        };
        /**
         * Level
         * @enum {string}
         */
        Level: "error" | "incomplete" | "warning";
        /** LinkOut */
        LinkOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            prerequisite: components["schemas"]["ConceptRef"];
            dependent: components["schemas"]["ConceptRef"];
            /**
             * State
             * @enum {string}
             */
            state: "PROPOSED" | "APPROVED" | "REJECTED";
            /**
             * Source
             * @enum {string}
             */
            source: "AI" | "PERSON";
            /** Reason */
            reason: string;
            /** Decided By */
            decided_by: string | null;
            /** Decided At */
            decided_at: string | null;
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** LinkPage */
        LinkPage: {
            /** Data */
            data: components["schemas"]["LinkOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** LinkRunEstimate */
        LinkRunEstimate: {
            /**
             * Discipline
             * @description The subject's name, for example Physics.
             */
            discipline: string;
            /** Concepts */
            concepts: number;
            /** Batches */
            batches: number;
            /**
             * Estimate Usd
             * @description The most this could cost, from the model's prices and the longest answers allowed. It is an estimate: the real cost is usually lower. Null when the model has no known price.
             */
            estimate_usd: string | null;
        };
        /** LinkRunList */
        LinkRunList: {
            /** Data */
            data: components["schemas"]["LinkRunOut"][];
        };
        /** LinkRunOut */
        LinkRunOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Discipline */
            discipline: string;
            /**
             * Subject Id
             * Format: uuid
             */
            subject_id: string;
            /**
             * Requested By
             * Format: uuid
             */
            requested_by: string;
            /**
             * Model Id
             * Format: uuid
             */
            model_id: string;
            /**
             * State
             * @description RUNNING, DONE, PARTIAL, FAILED or CANCELLED.
             */
            state: string;
            /** Concepts Total */
            concepts_total: number;
            /** Batches Total */
            batches_total: number;
            /** Batches Done */
            batches_done: number;
            /** Batches Failed */
            batches_failed: number;
            /** Estimate Usd */
            estimate_usd: string | null;
            /** Cost Usd */
            cost_usd: string;
            /**
             * Proposed
             * @description Links saved for review.
             */
            proposed: number;
            /**
             * Dropped
             * @description Proposals not saved, by reason (UNKNOWN_ID, SELF, DUPLICATE, TOO_MANY, NOT_IN_BATCH, BAD_ENTRY, NOT_ACTIVE, EXISTS, REJECTED_BEFORE, CYCLE, LIMIT, REFUSED).
             */
            dropped: {
                [key: string]: number;
            };
            /** Error Code */
            error_code: string | null;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
        };
        /** LiveStatus */
        LiveStatus: {
            /**
             * Status
             * @constant
             */
            status: "ok";
        };
        /** LockedOut */
        LockedOut: {
            /** Data */
            data: components["schemas"]["LockedPartsOut"][];
        };
        /** LockedPartsOut */
        LockedPartsOut: {
            operation: components["schemas"]["Operation"];
            /** Safety Preamble */
            safety_preamble: string;
            /** Required Placeholders */
            required_placeholders: string[];
            /** Optional Placeholders */
            optional_placeholders: string[];
            /** Max Instruction Chars */
            max_instruction_chars: number;
        };
        /** LoginMethods */
        LoginMethods: {
            /**
             * Password
             * @description The account has a password.
             */
            password: boolean;
            google: components["schemas"]["GoogleStatus"];
        };
        /** LoginRequest */
        LoginRequest: {
            /**
             * Email
             * Format: email
             */
            email: string;
            /** Password */
            password: string;
        };
        /** LoginResponse */
        LoginResponse: {
            user: components["schemas"]["Me"];
            /**
             * Csrf Token
             * @description Send back in the X-CSRF-Token header on changes.
             */
            csrf_token: string;
        };
        /** MarkedRead */
        MarkedRead: {
            /**
             * Updated
             * @description How many unread notifications were marked as read.
             */
            updated: number;
        };
        /** MarksIn */
        MarksIn: {
            /** Correct */
            correct: number;
            /** Wrong */
            wrong: number;
        };
        /** MathmlIn */
        MathmlIn: {
            /** Mathml */
            mathml: string;
        };
        /** Me */
        Me: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Display Name */
            display_name: string;
            /** Is Platform Admin */
            is_platform_admin: boolean;
            /**
             * Second Factor
             * @description Platform admins must pass a second factor each time they sign in (B-12). `PENDING`: signed in with the password only, so every endpoint except `/auth/2fa/*`, `/me` and sign-out answers `SECOND_FACTOR_REQUIRED`.
             * @enum {string}
             */
            second_factor: "NOT_REQUIRED" | "PENDING" | "VERIFIED";
            organization: components["schemas"]["MyOrganization"] | null;
            /** Acting Organization Id */
            acting_organization_id: string | null;
            /**
             * Acting Organization Name
             * @description Name of the coaching a platform admin is acting in.
             */
            acting_organization_name?: string | null;
        };
        /** MemberOut */
        MemberOut: {
            /**
             * Membership Id
             * Format: uuid
             */
            membership_id: string;
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Display Name */
            display_name: string;
            /**
             * Email
             * @description Sign-in email; null only for an account without one
             */
            email: string | null;
            /**
             * Role
             * @description OWNER, ADMIN or FACULTY
             */
            role: string;
            /**
             * Status
             * @description Membership: ACTIVE or REMOVED
             */
            status: string;
            /**
             * Account Status
             * @description INVITED (not activated yet), ACTIVE or DISABLED
             */
            account_status: string;
            /**
             * Grants
             * @description Faculty grants (Owner and admins hold all implicitly)
             */
            grants: string[];
            /** Revision */
            revision: number;
            /**
             * Joined At
             * Format: date-time
             */
            joined_at: string;
            /**
             * Actions
             * @description What you may do to this member now: NEW_ACTIVATION_LINK, NEW_RESET_LINK, SET_GRANTS, CHANGE_ROLE, REMOVE, TRANSFER_OWNERSHIP. The web app shows only these buttons; the API checks again on every request.
             */
            actions: string[];
        };
        /** MemberPage */
        MemberPage: {
            /** Data */
            data: components["schemas"]["MemberOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** MergeConcept */
        MergeConcept: {
            /**
             * Target Id
             * Format: uuid
             * @description The concept to merge into: it stays, the other redirects.
             */
            target_id: string;
        };
        /**
         * MergeReport
         * @description What a merge does (or did). Sent as a preview first, so nobody merges blind.
         */
        MergeReport: {
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Source Name */
            source_name: string;
            /**
             * Target Id
             * Format: uuid
             */
            target_id: string;
            /** Target Name */
            target_name: string;
            /**
             * Aliases Added
             * @description The merged concept's name and aliases.
             */
            aliases_added: string[];
            /** Links Moved */
            links_moved: number;
            /**
             * Links Dropped
             * @description Links that would be duplicates or links to itself.
             */
            links_dropped: number;
            /**
             * Redirected Before
             * @description Earlier merges that now point at the target.
             */
            redirected_before: number;
            /**
             * Questions Tagged
             * @description Questions that carry the merged concept (a number).
             */
            questions_tagged: number;
        };
        /** MergeResult */
        MergeResult: {
            /** @description The merged concept, now redirecting to the target. */
            concept: components["schemas"]["ConceptOut"];
            report: components["schemas"]["MergeReport"];
        };
        /** MixIn */
        MixIn: {
            /** Easy */
            easy: number;
            /** Middle */
            middle: number;
            /** Hard */
            hard: number;
        };
        /**
         * Mode
         * @description Now runs at once; Economy is a batch run at the provider's lower price, finished later.
         * @enum {string}
         */
        Mode: "NOW" | "ECONOMY";
        /** ModelAnswer */
        ModelAnswer: {
            /** Model */
            model: string;
            /**
             * Answer
             * @description Null when the run failed.
             */
            answer: {
                [key: string]: unknown;
            } | null;
            /**
             * Agrees
             * @description With the stored key. Null when there is no answer.
             */
            agrees: boolean | null;
        };
        /** ModelChoiceOut */
        ModelChoiceOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            provider: components["schemas"]["Provider"];
            /** Display Name */
            display_name: string;
            /**
             * Price In Per Mtok
             * @description US dollars per million input tokens; null = unknown.
             */
            price_in_per_mtok: string | null;
            /**
             * Price Out Per Mtok
             * @description US dollars per million output tokens; null = unknown.
             */
            price_out_per_mtok: string | null;
            /**
             * Economy
             * @description Whether an Economy (batch) run is possible with this model.
             */
            economy: boolean;
        };
        /**
         * ModelKind
         * @description What a model is for: answering (``CHAT``) or turning text into numbers that can be compared
         *     (``EMBEDDING``, M11, ADR-0031).
         * @enum {string}
         */
        ModelKind: "CHAT" | "EMBEDDING";
        /** ModelOut */
        ModelOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            provider: components["schemas"]["Provider"];
            /** Model Id */
            model_id: string;
            /** Display Name */
            display_name: string;
            /** Enabled */
            enabled: boolean;
            /**
             * Available
             * @description False when the provider's list no longer includes it; it cannot be enabled.
             */
            available: boolean;
            /** @description Effective: `CHAT` answers questions, `EMBEDDING` is only for Find similar. */
            kind: components["schemas"]["ModelKind"];
            /**
             * Supports Vision
             * @description Effective: the overlay, else the provider's.
             */
            supports_vision: boolean | null;
            /**
             * Supports Json
             * @description Effective: the overlay, else the provider's.
             */
            supports_json: boolean | null;
            /** Context Tokens */
            context_tokens: number | null;
            /**
             * Price In Per Mtok
             * @description US dollars per million input tokens, effective; null = unknown.
             */
            price_in_per_mtok: string | null;
            /**
             * Price Out Per Mtok
             * @description US dollars per million output tokens, effective; null = unknown.
             */
            price_out_per_mtok: string | null;
            /**
             * Price Source
             * @enum {string}
             */
            price_source: "PROVIDER" | "ADMIN" | "UNKNOWN";
            /**
             * Batch Supported
             * @description Whether Economy (batch) runs are offered: only when the admin says so.
             */
            batch_supported: boolean;
            /** Batch Discount */
            batch_discount: string | null;
            overlay: components["schemas"]["OverlayOut"];
            /**
             * Fetched At
             * Format: date-time
             */
            fetched_at: string;
            /** Revision */
            revision: number;
        };
        /** ModelRef */
        ModelRef: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            provider: components["schemas"]["Provider"];
            /** Model Id */
            model_id: string;
            /** Display Name */
            display_name: string;
            /** Enabled */
            enabled: boolean;
            /** Available */
            available: boolean;
        };
        /** ModelsOut */
        ModelsOut: {
            /** Data */
            data: components["schemas"]["ModelOut"][];
            /** Providers */
            providers: components["schemas"]["ProviderStateOut"][];
        };
        /** MyOrganization */
        MyOrganization: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Display Name */
            display_name: string;
            /** Role */
            role: string;
            /**
             * Grants
             * @description Grants in effect (Owner and admins hold all of them), sorted by name.
             */
            grants: string[];
        };
        /** NeighbourEdge */
        NeighbourEdge: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Prerequisite Id
             * Format: uuid
             */
            prerequisite_id: string;
            /**
             * Dependent Id
             * Format: uuid
             */
            dependent_id: string;
            /** Reason */
            reason: string;
            /**
             * Source
             * @enum {string}
             */
            source: "AI" | "PERSON";
        };
        /**
         * Neighbourhood
         * @description What a concept leads to and needs, by approved links, up to ``depth`` steps each way.
         */
        Neighbourhood: {
            /**
             * Concept Id
             * Format: uuid
             */
            concept_id: string;
            /** Depth */
            depth: number;
            /**
             * Nodes
             * @description The concept itself and every concept in `edges`.
             */
            nodes: components["schemas"]["ConceptRef"][];
            /** Edges */
            edges: components["schemas"]["NeighbourEdge"][];
            /**
             * Truncated
             * @description True when more links exist than were returned.
             */
            truncated: boolean;
        };
        /** NewOwner */
        NewOwner: {
            /**
             * Email
             * Format: email
             */
            email: string;
            /** Display Name */
            display_name: string;
        };
        /** NodeOut */
        NodeOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "CLASS" | "SUBJECT" | "CHAPTER" | "TOPIC" | "SUBTOPIC";
            /** Parent Id */
            parent_id: string | null;
            /** Name */
            name: string;
            /** Labels */
            labels: {
                [key: string]: string;
            };
            /**
             * State
             * @description DEPRECATED items cannot be chosen for new questions.
             * @enum {string}
             */
            state: "ACTIVE" | "DEPRECATED";
            /** Sort Order */
            sort_order: number;
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** NodePage */
        NodePage: {
            /** Data */
            data: components["schemas"]["NodeOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** NotificationOut */
        NotificationOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @example REVIEW_RETURNED
             * @example QUESTION_PUBLISHED
             */
            kind: string;
            /**
             * Data
             * @description Ids and short facts (the question code, the reasons). Show as text only.
             */
            data: {
                [key: string]: unknown;
            };
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Read At
             * @description Null while unread.
             */
            read_at: string | null;
        };
        /** NotificationPage */
        NotificationPage: {
            /** Data */
            data: components["schemas"]["NotificationOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** NumericTemplateIn */
        NumericTemplateIn: {
            /** Variables */
            variables: components["schemas"]["NumericVariable"][];
            /**
             * Formula
             * @description For example `u + a * t`.
             */
            formula: string;
        };
        /** NumericTemplateOut */
        NumericTemplateOut: {
            template: components["schemas"]["NumericTemplateIn"] | null;
        };
        /** NumericVariable */
        NumericVariable: {
            /** Name */
            name: string;
            /**
             * Minimum
             * @description A decimal number as text.
             */
            minimum: string;
            /**
             * Maximum
             * @description A decimal number as text.
             */
            maximum: string;
            /**
             * Step
             * @description A decimal number as text.
             */
            step: string;
        };
        /** NumericVersionOut */
        NumericVersionOut: {
            /** Values */
            values: {
                [key: string]: string;
            };
            /** Answer */
            answer: string;
            /** Stem */
            stem: {
                [key: string]: unknown;
            }[];
            /**
             * Question Id
             * @description Set when a draft was made.
             */
            question_id: string | null;
            /** Code */
            code: string | null;
        };
        /** NumericVersionsOut */
        NumericVersionsOut: {
            /**
             * Versions
             * @description Fewer than asked if the ranges run out.
             */
            versions: components["schemas"]["NumericVersionOut"][];
        };
        /**
         * Op
         * @enum {string}
         */
        Op: "add" | "remove" | "replace";
        /**
         * Operation
         * @description What the AI can be asked to do to a question (M5 design note §8).
         * @enum {string}
         */
        Operation: "TAG" | "TRANSLATE" | "SOLVE" | "VERIFY";
        /** OperationChoiceOut */
        OperationChoiceOut: {
            operation: components["schemas"]["Operation"];
            /**
             * Default Model Id
             * @description The model offered first, or null when none is set or it cannot be used now.
             */
            default_model_id: string | null;
            mode: components["schemas"]["Mode"];
        };
        /** OperationOut */
        OperationOut: {
            operation: components["schemas"]["Operation"];
            default_model: components["schemas"]["ModelRef"] | null;
            mode: components["schemas"]["Mode"];
            /** Fallbacks */
            fallbacks: components["schemas"]["ModelRef"][];
            /**
             * Problem
             * @description Why a run would refuse the chosen model today; null when it can be used.
             */
            problem: ("MODEL_UNAVAILABLE" | "MODEL_DISABLED") | null;
            /**
             * Revision
             * @description 0 until first saved. Send it as the ETag.
             */
            revision: number;
        };
        /** OperationsOut */
        OperationsOut: {
            /** Data */
            data: components["schemas"]["OperationOut"][];
        };
        /** OrganizationOut */
        OrganizationOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Display Name */
            display_name: string;
            /**
             * Status
             * @description ACTIVE or SUSPENDED
             */
            status: string;
            /** Timezone */
            timezone: string;
            /**
             * Is Master
             * @description True for the platform owner's own Master coaching (at most one).
             * @default false
             */
            is_master: boolean;
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** OrganizationPage */
        OrganizationPage: {
            /** Data */
            data: components["schemas"]["OrganizationOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** OriginalsUsage */
        OriginalsUsage: {
            /** Files */
            files: number;
            /** Bytes */
            bytes: number;
        };
        /**
         * Outcome
         * @enum {string}
         */
        Outcome: "OK" | "SKIPPED" | "FAILED";
        /**
         * OverlayIn
         * @description Only what is sent changes. A value of `null` removes the admin's entry for that fact, so the
         *     provider's value counts again.
         */
        OverlayIn: {
            kind?: components["schemas"]["ModelKind"] | null;
            /** Supports Vision */
            supports_vision?: boolean | null;
            /** Supports Json */
            supports_json?: boolean | null;
            /** Price In */
            price_in?: number | string | null;
            /** Price Out */
            price_out?: number | string | null;
            /** Batch Supported */
            batch_supported?: boolean | null;
            /** Batch Discount */
            batch_discount?: number | string | null;
        };
        /**
         * OverlayOut
         * @description What the admin entered; null where nothing was entered (the provider's value counts).
         */
        OverlayOut: {
            kind: components["schemas"]["ModelKind"] | null;
            /** Supports Vision */
            supports_vision: boolean | null;
            /** Supports Json */
            supports_json: boolean | null;
            /** Price In */
            price_in: string | null;
            /** Price Out */
            price_out: string | null;
            /** Batch Supported */
            batch_supported: boolean | null;
            /** Batch Discount */
            batch_discount: string | null;
        };
        /** OwnershipTransferred */
        OwnershipTransferred: {
            /** @description Now an admin. */
            previous_owner: components["schemas"]["MemberOut"];
            new_owner: components["schemas"]["MemberOut"];
        };
        /** PageInfo */
        PageInfo: {
            /**
             * Next Cursor
             * @description Pass as `cursor` to get the next page.
             */
            next_cursor: string | null;
            /** Has More */
            has_more: boolean;
        };
        /** PagePicturesUsage */
        PagePicturesUsage: {
            /** Pages */
            pages: number;
            /**
             * Pages Not Counted
             * @description Pages made before sizes were kept. Their size is **not** in `bytes` yet.
             */
            pages_not_counted: number;
            /**
             * Bytes
             * @description Pictures, thumbnails and figure crops of the counted pages.
             */
            bytes: number;
        };
        /** PairingSummaryOut */
        PairingSummaryOut: {
            /** Questions */
            questions: number;
            /** Matched */
            matched: number;
            /** Conflict */
            conflict: number;
            /** Ambiguous */
            ambiguous: number;
            /** None */
            none: number;
            /**
             * Unmatched Key Lines
             * @description Key or solution lines no question was matched to (at most 100): never dropped.
             */
            unmatched_key_lines: components["schemas"]["KeyLineOut"][];
        };
        /** PaperQuestionOut */
        PaperQuestionOut: {
            /**
             * Master Id
             * Format: uuid
             */
            master_id: string;
            /** Code */
            code: string;
            /**
             * Content
             * @description The question's blocks and answer, no solution.
             */
            content: {
                [key: string]: unknown;
            };
            /**
             * Passage
             * @description The passage it sits under, if any.
             */
            passage: {
                [key: string]: unknown;
            }[] | null;
        };
        /** PaperQuestionsIn */
        PaperQuestionsIn: {
            /** Master Ids */
            master_ids: string[];
        };
        /** PassageCheckpointOut */
        PassageCheckpointOut: {
            /**
             * Id
             * Format: uuid
             * @description What a child question pins in `context.passage_revision_id`.
             */
            id: string;
            /** Number */
            number: number;
            /**
             * Frozen At
             * Format: date-time
             */
            frozen_at: string;
        };
        /** PassageChildList */
        PassageChildList: {
            /** Data */
            data: components["schemas"]["PassageChildOut"][];
            /** Latest Checkpoint Number */
            latest_checkpoint_number: number | null;
            /**
             * Hidden Count
             * @description Children that are other people's drafts which you may not open.
             */
            hidden_count: number;
            /**
             * Truncated
             * @description True when there are more children than this list holds (the first ones, by number, are shown).
             */
            truncated: boolean;
            /**
             * Next Number
             * @description The number for a new question: one more than the highest number among every question under the passage, including ones you may not open or that are not listed.
             */
            next_number: number;
        };
        /** PassageChildOut */
        PassageChildOut: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /** Question Type */
            question_type: string | null;
            /** Archived */
            archived: boolean;
            /**
             * Ordinal
             * @description The question's number within the passage.
             */
            ordinal: number | null;
            /**
             * Pinned Checkpoint Number
             * @description The checkpoint it was written with.
             */
            pinned_checkpoint_number: number;
            /**
             * Is Current
             * @description False when the passage has a newer checkpoint than the one it pins.
             */
            is_current: boolean;
        };
        /** PassageOut */
        PassageOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Working Revision Id
             * Format: uuid
             */
            working_revision_id: string;
            /**
             * Revision
             * @description Also the ETag of the working revision.
             */
            revision: number;
            /**
             * Created By
             * Format: uuid
             */
            created_by: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** @description The newest frozen revision, which a new child question pins; none until the first checkpoint. */
            latest_checkpoint: components["schemas"]["PassageCheckpointOut"] | null;
            /** Content */
            content: {
                [key: string]: unknown;
            };
            /**
             * Findings
             * @description Computed from the content on every read, never stored.
             */
            findings: components["schemas"]["FindingOut"][];
        };
        /** PassagePage */
        PassagePage: {
            /** Data */
            data: components["schemas"]["PassageSummary"][];
            page: components["schemas"]["PageInfo"];
        };
        /** PassageRevisionList */
        PassageRevisionList: {
            /** Data */
            data: components["schemas"]["PassageRevisionSummary"][];
        };
        /** PassageRevisionOut */
        PassageRevisionOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Number */
            number: number;
            /**
             * Working
             * @description The one being edited; the others are frozen checkpoints.
             */
            working: boolean;
            /**
             * Author Id
             * Format: uuid
             * @description Who saved it last.
             */
            author_id: string;
            /**
             * Content Hash
             * @description SHA-256 of the content; set when frozen.
             */
            content_hash: string | null;
            /** Frozen At */
            frozen_at: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Passage Id
             * Format: uuid
             */
            passage_id: string;
            /**
             * Newest Id
             * Format: uuid
             * @description The newest checkpoint of the same passage (this one, if it is the newest).
             */
            newest_id: string;
            /** Newest Number */
            newest_number: number;
            /** Content */
            content: {
                [key: string]: unknown;
            };
            /**
             * Findings
             * @description Computed as of now, with today's rules.
             */
            findings: components["schemas"]["FindingOut"][];
        };
        /** PassageRevisionSummary */
        PassageRevisionSummary: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Number */
            number: number;
            /**
             * Working
             * @description The one being edited; the others are frozen checkpoints.
             */
            working: boolean;
            /**
             * Author Id
             * Format: uuid
             * @description Who saved it last.
             */
            author_id: string;
            /**
             * Content Hash
             * @description SHA-256 of the content; set when frozen.
             */
            content_hash: string | null;
            /** Frozen At */
            frozen_at: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** PassageSummary */
        PassageSummary: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Title
             * @description The working revision's title; empty until one is written.
             */
            title: string;
            /**
             * Created By
             * Format: uuid
             */
            created_by: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Latest Checkpoint Number */
            latest_checkpoint_number: number | null;
        };
        /** PatternDrawOut */
        PatternDrawOut: {
            /** Seed */
            seed: number;
            /** Picks */
            picks: components["schemas"]["PatternPickOut"][];
            /**
             * Shortages
             * @description Places the bank could not fill.
             */
            shortages: components["schemas"]["ShortageOut"][];
            /**
             * Shares
             * @description How many questions each chapter was given.
             */
            shares: components["schemas"]["ShareOut"][];
        };
        /** PatternIn */
        PatternIn: {
            /**
             * Rows
             * @description In paper order.
             */
            rows: components["schemas"]["RowIn"][];
            /**
             * Groups
             * @description In paper order.
             */
            groups: components["schemas"]["GroupIn"][];
            /** @description Percent easy (1-3), middle (4-6), hard (7-10). None: any. */
            mix?: components["schemas"]["MixIn"] | null;
            /**
             * Sources
             * @description None: any source.
             */
            sources?: string[];
            /**
             * Leave Out Used
             * @description Leave out questions of saved tests.
             * @default true
             */
            leave_out_used: boolean;
            /**
             * Other Chapters
             * @description A short place may take from another chosen chapter.
             * @default false
             */
            other_chapters: boolean;
            /**
             * Near Difficulty
             * @description A short place may take from a nearby difficulty.
             * @default false
             */
            near_difficulty: boolean;
            /** Language */
            language?: string | null;
            /** Seed */
            seed?: number | null;
        };
        /** PatternPickOut */
        PatternPickOut: {
            /** Position */
            position: number;
            /** Group */
            group: number;
            /** Row */
            row: number;
            /**
             * Master Id
             * Format: uuid
             */
            master_id: string;
            /** Code */
            code: string;
            /** Question Type */
            question_type: string;
            /**
             * Chapter Id
             * Format: uuid
             */
            chapter_id: string;
            /** Difficulty */
            difficulty: number | null;
            /** Band */
            band: string;
            /** Marks Correct */
            marks_correct: number;
            /** Marks Wrong */
            marks_wrong: number;
            /**
             * Borrowed
             * @description OTHER_CHAPTER or NEAR_DIFFICULTY, when it was.
             */
            borrowed: string | null;
            /** Wanted Chapter Id */
            wanted_chapter_id: string | null;
        };
        /** PersonUsageOut */
        PersonUsageOut: {
            /**
             * Period
             * @description The month, `YYYY-MM`, in India time.
             */
            period: string;
            /**
             * Spent Usd
             * @description What providers billed (and what is reserved for runs in progress).
             */
            spent_usd: string;
            /**
             * Spent Inr
             * @description The same in rupees, at the rate in force when each cost was recorded.
             */
            spent_inr: string;
            /**
             * Limit Inr
             * @description The person's monthly budget (their own, else the coaching's default); null = none.
             */
            limit_inr: string | null;
            /**
             * Remaining Inr
             * @description What is left of the budget; null when there is no limit or no rate.
             */
            remaining_inr: string | null;
            /**
             * State
             * @description `WARNING` from 80 % of the budget, `REACHED` at 100 % (new runs are refused), `OFF` when a budget is set but no dollar-to-rupee rate has been entered.
             * @enum {string}
             */
            state: "NO_LIMIT" | "OK" | "WARNING" | "REACHED" | "OFF";
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Display Name */
            display_name: string | null;
        };
        /** PickOut */
        PickOut: {
            /** Position */
            position: number;
            /**
             * Master Id
             * Format: uuid
             */
            master_id: string;
            /** Code */
            code: string;
            /** Question Type */
            question_type: string;
            /** Marks Correct */
            marks_correct: number;
            /** Marks Wrong */
            marks_wrong: number;
        };
        /** PlaceFile */
        PlaceFile: {
            /**
             * Group Id
             * @description An existing group to put the file in...
             */
            group_id?: string | null;
            /**
             * New Group Label
             * @description ...or the name of a new group made for it (also how to take a file out of a group: give it a group of its own).
             */
            new_group_label?: string | null;
            /**
             * Role
             * @enum {string}
             */
            role: "PAPER" | "KEY" | "SOLUTIONS" | "MIXED" | "OTHER";
        };
        /** PlaceOut */
        PlaceOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
        };
        /** ProblemOut */
        ProblemOut: {
            /** Code */
            code: string;
            /** Message */
            message: string;
        };
        /** PromptDiffLineOut */
        PromptDiffLineOut: {
            /**
             * Op
             * @enum {string}
             */
            op: "same" | "removed" | "added";
            /** Text */
            text: string;
        };
        /** PromptDiffOut */
        PromptDiffOut: {
            /** Changed */
            changed: boolean;
            /** Lines */
            lines: components["schemas"]["PromptDiffLineOut"][];
            /** Temperature From */
            temperature_from: string | null;
            /** Temperature To */
            temperature_to: string | null;
        };
        /**
         * Provider
         * @enum {string}
         */
        Provider: "ANTHROPIC" | "OPENAI" | "GOOGLE" | "OPENROUTER";
        /** ProviderKeyOut */
        ProviderKeyOut: {
            provider: components["schemas"]["Provider"];
            /** Configured */
            configured: boolean;
            /**
             * Last4
             * @description The last four characters, so a person can tell which key is stored.
             */
            last4: string | null;
            /** Updated At */
            updated_at: string | null;
        };
        /** ProviderStateOut */
        ProviderStateOut: {
            provider: components["schemas"]["Provider"];
            /**
             * Configured
             * @description Whether the coaching has a key stored for it.
             */
            configured: boolean;
            /** Last Refreshed At */
            last_refreshed_at: string | null;
            /**
             * Last Error
             * @description The kind of failure of the last refresh (`AUTH`, `RATE_LIMITED`, `TIMEOUT`, `UNAVAILABLE`, `NO_KEY`, `KEY_UNREADABLE` ...), or null when it worked.
             */
            last_error: string | null;
        };
        /** PurgeIn */
        PurgeIn: {
            /**
             * Confirm Name
             * @description The file's name, typed by the person. The server compares it with the name it holds; a different name is refused (`INGEST_PURGE_NAME_MISMATCH`).
             */
            confirm_name: string;
        };
        /**
         * PurgePreviewOut
         * @description What deleting an original would remove and keep (G-10, M13-D4): shown before it is asked.
         */
        PurgePreviewOut: {
            /**
             * File Name
             * @description The name the person must type to confirm.
             */
            file_name: string;
            /**
             * Can Delete
             * @description False while the document is still being made (asking is then refused, 409), after deletion was asked for (it is in progress; asking again is safe) and after it is done (asking is refused, 409).
             */
            can_delete: boolean;
            /**
             * Pages
             * @description Pages whose pictures and text will go.
             */
            pages: number;
            /**
             * Picture Files
             * @description Stored page pictures, thumbnails and figure crops.
             */
            picture_files: number;
            /**
             * Text Pages
             * @description Pages whose text will go.
             */
            text_pages: number;
            /**
             * Bytes
             * @description The original plus its counted page pictures.
             */
            bytes: number;
            /**
             * Open Candidates
             * @description Candidate questions still waiting for a decision. They are closed as 'The source file was deleted.'
             */
            open_candidates: number;
            /**
             * Questions Kept
             * @description Questions made from this file. All of them stay.
             */
            questions_kept: number;
            /**
             * Backups Note
             * @description Words for the screen: backups keep the file until they expire.
             */
            backups_note: string;
        };
        /** QualityOut */
        QualityOut: {
            /**
             * Start
             * Format: date
             */
            start: string;
            /**
             * End
             * Format: date
             */
            end: string;
            /** Data */
            data: components["schemas"]["QualityRowOut"][];
            /**
             * Test Runs
             * @description Runs left out because they were tests.
             */
            test_runs: number;
            /**
             * Cancelled Runs
             * @description Runs left out because they were cancelled.
             */
            cancelled_runs: number;
            /**
             * Unfinished Runs
             * @description Runs left out because they had not finished.
             */
            unfinished_runs: number;
            /**
             * Truncated
             * @description More runs than the 5,000 the table reads: narrow the dates to see them all.
             */
            truncated: boolean;
        };
        /** QualityRowOut */
        QualityRowOut: {
            operation: components["schemas"]["Operation"];
            /**
             * Model
             * @description The model that answered; empty when none did.
             */
            model: string | null;
            /**
             * Prompt Name
             * @description The prompt's name; empty for a one-off prompt.
             */
            prompt_name: string | null;
            /**
             * Prompt Version
             * @description The prompt's version number, if it has one.
             */
            prompt_version: number | null;
            /**
             * Prompt Source
             * @description ONE_OFF, PERSONAL, COACHING or PLATFORM.
             */
            prompt_source: string;
            /**
             * Runs
             * @description Finished runs counted: succeeded and failed.
             */
            runs: number;
            /** Succeeded */
            succeeded: number;
            /** Failed */
            failed: number;
            /**
             * Success Percent
             * @description Succeeded out of finished, in whole percent.
             */
            success_percent: number | null;
            /**
             * Offered
             * @description Succeeded runs that suggested a change a person must apply (solve, verify, translate).
             */
            offered: number;
            /**
             * Applied
             * @description Of those, how many a person applied.
             */
            applied: number;
            /** Applied Percent */
            applied_percent: number | null;
            /**
             * Fields Checked
             * @description Fields the AI wrote (labels, or answer and solution) in applied runs whose question was later sent for review.
             */
            fields_checked: number;
            /**
             * Fields Kept
             * @description Of those, how many are unchanged in what was sent in.
             */
            fields_kept: number;
            /** Kept Percent */
            kept_percent: number | null;
            /**
             * Median Cost Usd
             * @description Typical cost of a run in US dollars.
             */
            median_cost_usd: string | null;
            /**
             * Median Seconds
             * @description Typical time of a run, in seconds.
             */
            median_seconds: string | null;
            /**
             * Too Few
             * @description Fewer than 20 runs: the shares mean little.
             */
            too_few: boolean;
        };
        /** QuestionOut */
        QuestionOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Code
             * @description The permanent 6-character code, never reused.
             */
            code: string;
            /** Version Number */
            version_number: number;
            /**
             * Revision
             * @description Also the ETag of the working revision.
             */
            revision: number;
            /** @description Where the version is in the review workflow. */
            state: components["schemas"]["State"];
            /**
             * Flow Etag
             * @description The workflow ETag, e.g. `"flow-3"`: send it in `If-Match` for every step after submit. It moves with every change of state.
             */
            flow_etag: string;
            /**
             * Allowed Steps
             * @description The steps you may take now. The screen shows exactly these.
             */
            allowed_steps: components["schemas"]["Step"][];
            /**
             * Review Barred
             * @description You sent this version in and the coaching requires someone else to review it (E-03): that is why passing QC and approving are not among your steps.
             * @default false
             */
            review_barred: boolean;
            /**
             * Review Revision Id
             * @description The frozen revision under review, shown instead of the working copy; null while the question is a draft or returned.
             */
            review_revision_id: string | null;
            /** Archived */
            archived: boolean;
            /**
             * Created By
             * Format: uuid
             */
            created_by: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Content */
            content: {
                [key: string]: unknown;
            };
            /**
             * Findings
             * @description Computed from the content on every read, never stored.
             */
            findings: components["schemas"]["FindingOut"][];
            /** @description Null unless this question is a translation of another one (M5). */
            translation_of?: components["schemas"]["TranslationOfOut"] | null;
            /** @description Null unless this question was made as a variant of another one (M11). */
            variant_of?: components["schemas"]["VariantOfOut"] | null;
        };
        /** QuestionPage */
        QuestionPage: {
            /** Data */
            data: components["schemas"]["QuestionSummary"][];
            page: components["schemas"]["PageInfo"];
        };
        /** QuestionPicturesUsage */
        QuestionPicturesUsage: {
            /** Pictures */
            pictures: number;
            /** Bytes */
            bytes: number;
        };
        /** QuestionSourceOut */
        QuestionSourceOut: {
            /** Name */
            name: string;
            /** Questions */
            questions: number;
        };
        /** QuestionSummary */
        QuestionSummary: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Code */
            code: string;
            /**
             * Question Type
             * @description From the content; null while not chosen.
             */
            question_type: string | null;
            /** Archived */
            archived: boolean;
            /**
             * Created By
             * Format: uuid
             */
            created_by: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            finding_counts: components["schemas"]["FindingCounts"];
        };
        /** QueueCounts */
        QueueCounts: {
            /**
             * Waiting For Qc
             * @description In review, waiting for QC.
             */
            waiting_for_qc: number;
            /**
             * Waiting For Approval
             * @description Passed QC, waiting for approval.
             */
            waiting_for_approval: number;
            /**
             * Waiting To Publish
             * @description Approved, waiting to be published.
             */
            waiting_to_publish: number;
            /**
             * Returned To Me
             * @description Questions you sent in that came back with reasons.
             */
            returned_to_me: number;
        };
        /** QueueItem */
        QueueItem: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /** Question Type */
            question_type: string | null;
            /** Language */
            language: string | null;
            /**
             * Subject Id
             * @description Look the name up in the coaching's syllabus.
             */
            subject_id: string | null;
            /** Chapter Id */
            chapter_id: string | null;
            state: components["schemas"]["QueueState"];
            /**
             * Version Number
             * @description 2 or more for a correction of a published question.
             */
            version_number: number;
            /**
             * Submitted By
             * Format: uuid
             * @description Whoever sent this version in for review.
             */
            submitted_by: string;
            /**
             * Waiting Since
             * Format: date-time
             * @description When it entered its present state.
             */
            waiting_since: string;
            /**
             * Review Barred
             * @description You sent this version in and the coaching requires someone else to review it (E-03), so you may not pass QC on it or approve it.
             * @default false
             */
            review_barred: boolean;
            /**
             * Overdue
             * @description It has waited more than 3 days at this step (Q-07).
             * @default false
             */
            overdue: boolean;
        };
        /** QueuePage */
        QueuePage: {
            /** Data */
            data: components["schemas"]["QueueItem"][];
            page: components["schemas"]["PageInfo"];
        };
        /**
         * QueueState
         * @description The views of the queue. Nothing else is a queue state: drafts and published questions are
         *     not waiting for anyone.
         * @enum {string}
         */
        QueueState: "IN_REVIEW" | "QC_PASSED" | "APPROVED" | "CHANGES_REQUESTED";
        /** ReadyStatus */
        ReadyStatus: {
            /**
             * Status
             * @enum {string}
             */
            status: "ok" | "unavailable";
            /**
             * Database
             * @enum {string}
             */
            database: "ok" | "unavailable";
            /**
             * Migrations
             * @enum {string}
             */
            migrations: "ok" | "pending" | "unknown";
        };
        /** RecoveryCodes */
        RecoveryCodes: {
            /**
             * Recovery Codes
             * @description Shown this one time only. Each works once, in place of a 6-digit code.
             */
            recovery_codes: string[];
        };
        /** RedeemLinkRequest */
        RedeemLinkRequest: {
            /**
             * Token
             * @description The part after # in the link.
             */
            token: string;
            /**
             * Password
             * @description The new password (at least 12 characters).
             */
            password: string;
        };
        /** RefreshIn */
        RefreshIn: {
            provider: components["schemas"]["Provider"];
        };
        /** RefreshOut */
        RefreshOut: {
            /**
             * Job Id
             * Format: uuid
             */
            job_id: string;
        };
        /** RegistryOut */
        RegistryOut: {
            /** Labels */
            labels: components["schemas"]["LabelOut"][];
            /**
             * Flag Prefix
             * @description Keys that start with this are flags
             */
            flag_prefix: string;
            /**
             * Free Namespaces
             * @description Prefixes for free working notes
             */
            free_namespaces: string[];
            /** Max Value Bytes */
            max_value_bytes: number;
        };
        /** RejectCandidate */
        RejectCandidate: {
            /** Reason */
            reason: string;
        };
        /** RemoveMember */
        RemoveMember: {
            /**
             * Expected Role
             * @description The role the screen showed. If they have another role now, nothing changes.
             * @enum {string}
             */
            expected_role: "OWNER" | "ADMIN" | "FACULTY";
        };
        /** RenameGroup */
        RenameGroup: {
            /** Label */
            label: string;
        };
        /** ResolveCheck */
        ResolveCheck: {
            /** Note */
            note: string;
        };
        /** ResolveRun */
        ResolveRun: {
            /**
             * Actual Usd
             * @description What the provider's own billing shows this run cost, in US dollars; omit when it cost nothing. Replaces the held reservation.
             */
            actual_usd?: number | string | null;
        };
        /**
         * ReturnIn
         * @description Why a question goes back to its author (E-06). The note is plain text.
         */
        ReturnIn: {
            /**
             * Reasons
             * @description One or more reasons from the fixed list.
             */
            reasons?: components["schemas"]["ReturnReason"][];
            /**
             * Note
             * @description What to fix, in at least 10 characters. Shown as text, never as markup.
             * @default
             */
            note: string;
        };
        /**
         * ReturnReason
         * @description Why a question is sent back. Stable codes, so the web can show them and later count them.
         * @enum {string}
         */
        ReturnReason: "ANSWER_WRONG" | "STATEMENT_UNCLEAR" | "OPTIONS_FLAWED" | "SOLUTION_WRONG" | "LABELS_WRONG" | "DIFFICULTY_OR_BLOOM_WRONG" | "DUPLICATE" | "FORMATTING" | "OTHER";
        /** ReviewSettingsOut */
        ReviewSettingsOut: {
            /**
             * Revision
             * @description Also the ETag; 0 until the coaching first saves.
             */
            revision: number;
            /**
             * Reviewer Must Differ
             * @description On: the person who sent a version for review may not pass QC on it or approve it (E-03). Off until an Owner or admin turns it on.
             */
            reviewer_must_differ: boolean;
            /**
             * Can Qc
             * @description Active members who may pass QC (Owner and admins included).
             */
            can_qc: number;
            /**
             * Can Approve
             * @description Active members who may approve (the same way).
             */
            can_approve: number;
        };
        /** ReviewerOut */
        ReviewerOut: {
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
            /** Subject Ids */
            subject_ids: string[];
            /**
             * Decisions
             * @description Review steps taken in the last 30 days.
             */
            decisions: number;
            /**
             * Median Hours
             * @description The middle time from an item starting to wait to this person deciding it.
             */
            median_hours: number | null;
        };
        /** ReviewerSubjectsIn */
        ReviewerSubjectsIn: {
            /**
             * Subject Ids
             * @description Empty takes them all away.
             */
            subject_ids: string[];
        };
        /** ReviewersOut */
        ReviewersOut: {
            /** Data */
            data: components["schemas"]["ReviewerOut"][];
        };
        /** RevisionList */
        RevisionList: {
            /** Data */
            data: components["schemas"]["RevisionSummary"][];
        };
        /** RevisionOut */
        RevisionOut: {
            /**
             * Id
             * Format: uuid
             * @description Names this saved text in the diff route.
             */
            id: string;
            /**
             * Number
             * @description Counts up within the version.
             */
            number: number;
            /**
             * Working
             * @description The one being edited; the others are frozen checkpoints.
             */
            working: boolean;
            /** Version Number */
            version_number: number;
            /**
             * Author Id
             * Format: uuid
             * @description Who saved it last.
             */
            author_id: string;
            /**
             * Content Hash
             * @description SHA-256 of the content; set when frozen.
             */
            content_hash: string | null;
            /** Frozen At */
            frozen_at: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Content */
            content: {
                [key: string]: unknown;
            };
            /**
             * Findings
             * @description Computed as of now, with today's rules.
             */
            findings: components["schemas"]["FindingOut"][];
        };
        /** RevisionSummary */
        RevisionSummary: {
            /**
             * Id
             * Format: uuid
             * @description Names this saved text in the diff route.
             */
            id: string;
            /**
             * Number
             * @description Counts up within the version.
             */
            number: number;
            /**
             * Working
             * @description The one being edited; the others are frozen checkpoints.
             */
            working: boolean;
            /** Version Number */
            version_number: number;
            /**
             * Author Id
             * Format: uuid
             * @description Who saved it last.
             */
            author_id: string;
            /**
             * Content Hash
             * @description SHA-256 of the content; set when frozen.
             */
            content_hash: string | null;
            /** Frozen At */
            frozen_at: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** RowIn */
        RowIn: {
            /** Question Type */
            question_type: string;
            /**
             * Count
             * @description How many in each subject group.
             */
            count: number;
            /**
             * Marks Correct
             * @default 4
             */
            marks_correct: number;
            /**
             * Marks Wrong
             * @default -1
             */
            marks_wrong: number;
            /**
             * Attempt
             * @description How many of them a student answers, at most ``count``. None: all.
             */
            attempt?: number | null;
        };
        /** RunAttemptOut */
        RunAttemptOut: {
            /** Position */
            position: number;
            /** Model */
            model: string;
            /**
             * Outcome
             * @description `OK`, or the kind of failure (`TIMEOUT`, `RATE_LIMITED`...).
             */
            outcome: string;
            /** Tokens In */
            tokens_in: number | null;
            /** Tokens Out */
            tokens_out: number | null;
            /** Latency Ms */
            latency_ms: number | null;
        };
        /** RunOptionsOut */
        RunOptionsOut: {
            /** Operations */
            operations: components["schemas"]["OperationChoiceOut"][];
            /** Models */
            models: components["schemas"]["ModelChoiceOut"][];
        };
        /** RunOut */
        RunOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            operation: components["schemas"]["Operation"];
            mode: components["schemas"]["Mode"];
            /**
             * Status
             * @description The coarse state: `RUNNING` until the run has ended (an Economy run that is waiting is `RUNNING`), then `SUCCEEDED`, or `FAILED` when it ended without a result that was applied or offered (including cancelled, expired and unconfirmed runs). `phase` says exactly which.
             * @enum {string}
             */
            status: "RUNNING" | "SUCCEEDED" | "FAILED";
            /**
             * Phase
             * @description **Extensible: new values may be added, and a client must treat one it does not know as still in progress.** `RUNNING` (a Now run in progress); for an Economy run `QUEUED`, `SUBMITTING`, `SUBMITTED`, then an ending: `SUCCEEDED`, `FAILED`, `CANCELLED`, `EXPIRED`, or `SUBMISSION_UNKNOWN` (the provider never confirmed it; an admin must settle it).
             */
            phase: string;
            /**
             * Cancel Requested
             * @description The person asked to cancel; whatever still arrives is never applied.
             */
            cancel_requested: boolean;
            /**
             * Apply Status
             * @description What happened to the result: applied to the question, not applied (a test, a suggestion or a failure), out of date (the question changed meanwhile) or needing review (the person can no longer edit it).
             * @enum {string}
             */
            apply_status: "NOT_APPLIED" | "APPLIED" | "OUT_OF_DATE" | "NEEDS_REVIEW";
            /** Is Test */
            is_test: boolean;
            /**
             * Requested By
             * Format: uuid
             */
            requested_by: string;
            /**
             * Prompt Source
             * @enum {string}
             */
            prompt_source: "ONE_OFF" | "PERSONAL" | "COACHING" | "PLATFORM";
            /** Prompt Version Id */
            prompt_version_id: string | null;
            /**
             * Answered By
             * @description The model that answered, after any fallback.
             */
            answered_by: string | null;
            /**
             * Result
             * @description `output`: what the model chose. `before`: what it replaced.
             */
            result: {
                [key: string]: unknown;
            } | null;
            /** Error Code */
            error_code: string | null;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Attempts */
            attempts: components["schemas"]["RunAttemptOut"][];
        };
        /** RunsOut */
        RunsOut: {
            /** Data */
            data: components["schemas"]["RunOut"][];
        };
        /** SameAs */
        SameAs: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
        };
        /** SaveAnswerRules */
        SaveAnswerRules: {
            /**
             * Defaults
             * @description The coaching's values by setting name; leave out what is not changed.
             */
            defaults: {
                [key: string]: unknown;
            };
            /**
             * Exams
             * @description Values by exam id, each on top of the coaching's own. An exam with none is left out.
             */
            exams?: {
                [key: string]: {
                    [key: string]: unknown;
                };
            };
        };
        /** SaveBudget */
        SaveBudget: {
            /**
             * Monthly Inr
             * @description 0 means this person may not use AI.
             */
            monthly_inr: number | string;
        };
        /** SaveEmbedding */
        SaveEmbedding: {
            /** Enabled */
            enabled: boolean;
            /**
             * Model Id
             * @description An embedding model from the model list.
             */
            model_id: string | null;
            /** Monthly Cap Usd */
            monthly_cap_usd: number | string;
        };
        /** SaveIngestSettings */
        SaveIngestSettings: {
            /** Model Id */
            model_id: string | null;
        };
        /** SaveOperation */
        SaveOperation: {
            /**
             * Default Model Id
             * @description The model offered first (an id from the model list), or null for none.
             */
            default_model_id: string | null;
            /** @default NOW */
            mode: components["schemas"]["Mode"];
            /**
             * Fallback Model Ids
             * @description Tried in order if the first model fails in a way that may pass.
             */
            fallback_model_ids?: string[];
        };
        /** SavePassage */
        SavePassage: {
            /**
             * Content
             * @description The whole content, replacing the working revision's. Gaps are fine.
             */
            content: {
                [key: string]: unknown;
            };
        };
        /** SavePatternIn */
        SavePatternIn: {
            /**
             * Rows
             * @description In paper order.
             */
            rows: components["schemas"]["RowIn"][];
            /**
             * Groups
             * @description In paper order.
             */
            groups: components["schemas"]["GroupIn"][];
            /** @description Percent easy (1-3), middle (4-6), hard (7-10). None: any. */
            mix?: components["schemas"]["MixIn"] | null;
            /**
             * Sources
             * @description None: any source.
             */
            sources?: string[];
            /**
             * Leave Out Used
             * @description Leave out questions of saved tests.
             * @default true
             */
            leave_out_used: boolean;
            /**
             * Other Chapters
             * @description A short place may take from another chosen chapter.
             * @default false
             */
            other_chapters: boolean;
            /**
             * Near Difficulty
             * @description A short place may take from a nearby difficulty.
             * @default false
             */
            near_difficulty: boolean;
            /** Language */
            language?: string | null;
            /** Seed */
            seed?: number | null;
            /** Name */
            name: string;
            /** Total Minutes */
            total_minutes?: number | null;
            /**
             * Picks
             * @description The previewed paper, in order, after swaps and removals. Checked again. None: draw it now (refused while anything is short).
             */
            picks?: components["schemas"]["ChosenIn"][] | null;
        };
        /** SaveQuestion */
        SaveQuestion: {
            /**
             * Content
             * @description The whole content, replacing the working revision's. Gaps are fine.
             */
            content: {
                [key: string]: unknown;
            };
        };
        /** SaveReviewSettings */
        SaveReviewSettings: {
            /**
             * Reviewer Must Differ
             * @description Turn the rule on or off.
             */
            reviewer_must_differ: boolean;
        };
        /** SaveSettings */
        SaveSettings: {
            /**
             * Usd To Inr
             * @description Null clears it.
             */
            usd_to_inr: number | string | null;
            /**
             * Default Budget Inr
             * @description Null = no limit.
             */
            default_budget_inr: number | string | null;
        };
        /** SaveVersion */
        SaveVersion: {
            /** @description Where the prompt lives: coaching, personal or (platform admin) platform. */
            scope: components["schemas"]["Scope"];
            operation: components["schemas"]["Operation"];
            /**
             * Template Id
             * @description Add to this prompt; otherwise the prompt is found or started.
             */
            template_id?: string | null;
            /**
             * Name
             * @description Required to start a personal prompt.
             */
            name?: string | null;
            /**
             * Target Language
             * @description Translation only: a coaching prompt for one target language.
             */
            target_language?: string | null;
            /** Instructions */
            instructions: string;
            /** Temperature */
            temperature?: number | string | null;
            /** Change Note */
            change_note: string;
        };
        /** SavedVersion */
        SavedVersion: {
            template: components["schemas"]["TemplateOut"];
            version: components["schemas"]["VersionOut"];
        };
        /**
         * Scope
         * @description Whose prompt it is: the platform's, one coaching's, or one person's (prompt spec §4).
         * @enum {string}
         */
        Scope: "PLATFORM" | "COACHING" | "PERSONAL";
        /** SecondFactorStatus */
        SecondFactorStatus: {
            /**
             * Enrolled
             * @description An authenticator app has been set up and confirmed.
             */
            enrolled: boolean;
            /**
             * Session Verified
             * @description This session has passed the second factor.
             */
            session_verified: boolean;
            /**
             * Recovery Remaining
             * @description Recovery codes not used yet.
             */
            recovery_remaining: number;
            /**
             * Locked Until
             * @description Set while too many wrong codes were entered; codes are refused until then.
             */
            locked_until: string | null;
        };
        /**
         * SegmentKind
         * @enum {string}
         */
        SegmentKind: "equal" | "insert" | "delete";
        /** SegmentOut */
        SegmentOut: {
            kind: components["schemas"]["SegmentKind"];
            /** Text */
            text: string;
        };
        /** SetGrants */
        SetGrants: {
            /**
             * Grants
             * @description The complete new set (an empty list removes all); repeats count once.
             * @example [
             *       "QC",
             *       "APPROVE"
             *     ]
             */
            grants: components["schemas"]["Grant"][];
        };
        /**
         * SetKey
         * @description The key as the provider gave it. Write-only: no response ever carries it.
         */
        SetKey: {
            /**
             * Key
             * Format: password
             * @description The provider's API key, as copied from the provider. It is sealed on the server and never shown again; only its last four characters are.
             */
            key: string;
        };
        /** SettingBounds */
        SettingBounds: {
            /**
             * Kind
             * @description A whole number, or a number written as text with at most two decimals.
             * @enum {string}
             */
            kind: "int" | "decimal";
            /** Low */
            low: number | string;
            /** High */
            high: number | string;
        };
        /** SettingsOut */
        SettingsOut: {
            /**
             * Usd To Inr
             * @description Rupees per US dollar, as the admin entered it. Null = not entered: budgets cannot be applied until it is.
             */
            usd_to_inr: string | null;
            /**
             * Default Budget Inr
             * @description Monthly budget per person in rupees where they have none of their own. Null = no limit.
             */
            default_budget_inr: string | null;
            /** Revision */
            revision: number;
        };
        /** ShareOut */
        ShareOut: {
            /** Group */
            group: number;
            /**
             * Chapter Id
             * Format: uuid
             */
            chapter_id: string;
            /** Share */
            share: number;
            /** In Bank */
            in_bank: number;
        };
        /** ShortageOut */
        ShortageOut: {
            /** Group */
            group: number;
            /** Row */
            row: number;
            /**
             * Chapter Id
             * Format: uuid
             */
            chapter_id: string;
            /** Band */
            band: string;
            /** Short */
            short: number;
        };
        /** SimilarOut */
        SimilarOut: {
            /** Data */
            data: components["schemas"]["SimilarQuestion"][];
            /**
             * Other Model
             * @description The question was prepared with a model that is no longer the chosen one, so it is compared only with questions of that model until it is prepared again.
             */
            other_model: boolean;
        };
        /**
         * SimilarQuestion
         * @description A question whose meaning is close to the one asked about (F-04).
         */
        SimilarQuestion: {
            question: components["schemas"]["BankItem"];
            /**
             * Closeness
             * @description How close, in words; the list is ordered by the exact distance.
             * @enum {string}
             */
            closeness: "VERY_CLOSE" | "CLOSE" | "RELATED";
            /**
             * Exact Duplicate
             * @description Also an exact duplicate of the question (the duplicate check lists it too).
             */
            exact_duplicate: boolean;
            /**
             * Distance
             * @description The cosine distance (0 is the same meaning), for admins only; else null.
             */
            distance: string | null;
        };
        /** SourceOut */
        SourceOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "BOOK" | "MODULE" | "TEST_SERIES" | "PYQ_PAPER" | "OTHER";
            /** Name */
            name: string;
            /**
             * State
             * @description DEPRECATED sources cannot be chosen for new questions.
             * @enum {string}
             */
            state: "ACTIVE" | "DEPRECATED";
            /** Revision */
            revision: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** SourcePage */
        SourcePage: {
            /** Data */
            data: components["schemas"]["SourceOut"][];
            page: components["schemas"]["PageInfo"];
        };
        /** SourcePlaces */
        SourcePlaces: {
            /**
             * Subjects
             * @description Each subject, named with its class, and its chapters, in syllabus order.
             */
            subjects: components["schemas"]["SubjectPlaces"][];
        };
        /** StartLinkRun */
        StartLinkRun: {
            /**
             * Subject Id
             * Format: uuid
             * @description A subject; the run covers every subject of the same name (all Physics).
             */
            subject_id: string;
            /**
             * Model Id
             * Format: uuid
             * @description One of the coaching's AI models (Admin, AI, Models).
             */
            model_id: string;
            /**
             * Dry Run
             * @description True answers with the estimate and starts nothing.
             * @default false
             */
            dry_run: boolean;
        };
        /** StartRun */
        StartRun: {
            operation: components["schemas"]["Operation"];
            /**
             * Extra Instructions
             * @description A few more instructions for this run only, added after the locked safety preamble.
             */
            extra_instructions?: string | null;
            /**
             * Prompt
             * @description A one-off prompt for this run only. It is checked like any prompt and kept on the run, nowhere else.
             */
            prompt?: string | null;
            /**
             * Personal Prompt Id
             * @description One of the person's own prompts; its latest version is used.
             */
            personal_prompt_id?: string | null;
            /**
             * Model Id
             * @description A model of the coaching; the operation's default when omitted.
             */
            model_id?: string | null;
            /**
             * Target Language
             * @description The language to translate into (`TRANSLATE` only), such as `hi`.
             */
            target_language?: string | null;
            /** @description `NOW` (normal price, answered at once) or `ECONOMY` (a batch at about half price, finished later, with a notification). The operation's default when omitted. */
            mode?: components["schemas"]["Mode"] | null;
            /**
             * Test
             * @description A test run: the same call and cost, but nothing is ever written to the question.
             * @default false
             */
            test: boolean;
        };
        /** StartVariants */
        StartVariants: {
            /**
             * Model Id
             * Format: uuid
             * @description A turned-on model that answers in the structured form.
             */
            model_id: string;
            /** Groups */
            groups: components["schemas"]["VariantGroup"][];
            /**
             * Instruction
             * @description Plain text, optional.
             * @default
             */
            instruction: string;
        };
        /** StartedRun */
        StartedRun: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * File Id
             * Format: uuid
             */
            file_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "RUNNING" | "DONE" | "PARTIAL" | "FAILED" | "CANCELLED";
            /** Pages Total */
            pages_total: number;
            /** Pages Done */
            pages_done: number;
            /** Pages Failed */
            pages_failed: number;
            /**
             * Prompt Version
             * @description Which built-in wording read the pages.
             */
            prompt_version: string;
            /** Error Code */
            error_code: string | null;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
        };
        /** StarterSyllabusOut */
        StarterSyllabusOut: {
            /**
             * Key
             * @example jee-physics
             */
            key: string;
            /**
             * Title
             * @example JEE Physics (Class 11 and 12)
             */
            title: string;
            /** Description */
            description: string;
            /**
             * Rows
             * @description How many syllabus items and concepts the file has.
             */
            rows: number;
        };
        /**
         * State
         * @enum {string}
         */
        State: "DRAFT" | "IN_REVIEW" | "CHANGES_REQUESTED" | "QC_PASSED" | "APPROVED" | "PUBLISHED";
        /**
         * Step
         * @enum {string}
         */
        Step: "SUBMIT" | "RETURN" | "PASS_QC" | "APPROVE" | "PUBLISH" | "WITHDRAW" | "START_CORRECTION";
        /** StorageFileOut */
        StorageFileOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** File Name */
            file_name: string;
            /** Kind */
            kind: string;
            /** State */
            state: string;
            /**
             * Byte Size
             * @description The original as it was sent.
             */
            byte_size: number;
            /**
             * Page Bytes
             * @description Its counted page pictures, thumbnails and figure crops.
             */
            page_bytes: number;
            /** Pages */
            pages: number;
            /** Pages Not Counted */
            pages_not_counted: number;
            /**
             * Questions Made
             * @description Questions made from this file. They stay if the file is ever deleted.
             */
            questions_made: number;
            /**
             * Uploaded By
             * Format: uuid
             */
            uploaded_by: string;
            /** Uploaded By Name */
            uploaded_by_name: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
        };
        /** StorageOut */
        StorageOut: {
            originals: components["schemas"]["OriginalsUsage"];
            page_pictures: components["schemas"]["PagePicturesUsage"];
            question_pictures: components["schemas"]["QuestionPicturesUsage"];
            /**
             * Total Bytes
             * @description The three parts above added up (counted bytes only).
             */
            total_bytes: number;
            /**
             * Files
             * @description The originals taking most space, first.
             */
            files: components["schemas"]["StorageFileOut"][];
            /**
             * Note
             * @description What the numbers leave out: old file versions kept for 30 days and backups.
             */
            note: string;
        };
        /** SubjectPlaces */
        SubjectPlaces: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Chapters */
            chapters: components["schemas"]["PlaceOut"][];
        };
        /** SwapIn */
        SwapIn: {
            /**
             * Rows
             * @description In paper order.
             */
            rows: components["schemas"]["RowIn"][];
            /**
             * Groups
             * @description In paper order.
             */
            groups: components["schemas"]["GroupIn"][];
            /** @description Percent easy (1-3), middle (4-6), hard (7-10). None: any. */
            mix?: components["schemas"]["MixIn"] | null;
            /**
             * Sources
             * @description None: any source.
             */
            sources?: string[];
            /**
             * Leave Out Used
             * @description Leave out questions of saved tests.
             * @default true
             */
            leave_out_used: boolean;
            /**
             * Other Chapters
             * @description A short place may take from another chosen chapter.
             * @default false
             */
            other_chapters: boolean;
            /**
             * Near Difficulty
             * @description A short place may take from a nearby difficulty.
             * @default false
             */
            near_difficulty: boolean;
            /** Language */
            language?: string | null;
            /** Seed */
            seed?: number | null;
            /** Group */
            group: number;
            /** Row */
            row: number;
            /**
             * Chapter Id
             * Format: uuid
             */
            chapter_id: string;
            /**
             * Band
             * @enum {string}
             */
            band: "EASY" | "MIDDLE" | "HARD" | "ANY";
            /**
             * Avoid
             * @description The paper's questions and those swapped out before: none of these comes back.
             */
            avoid?: string[];
        };
        /** TagsOut */
        TagsOut: {
            /**
             * Data
             * @description Tags already used in this coaching, most used first
             */
            data: string[];
        };
        /** TemplateOut */
        TemplateOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            scope: components["schemas"]["Scope"];
            operation: components["schemas"]["Operation"];
            /** Name */
            name: string;
            /** Target Language */
            target_language: string | null;
            /** Owner User Id */
            owner_user_id: string | null;
            /**
             * Revision
             * @description Send as the ETag to activate, reset, adopt or dismiss.
             */
            revision: number;
            /** @description The version in use (for a personal prompt, its latest). A coaching prompt with none follows the platform default. */
            active_version: components["schemas"]["VersionSummary"] | null;
            latest_version: components["schemas"]["VersionSummary"] | null;
            /** @description A newer platform default this coaching's prompt has not looked at yet. */
            update_available: components["schemas"]["VersionSummary"] | null;
        };
        /** TemplatesOut */
        TemplatesOut: {
            /** Data */
            data: components["schemas"]["TemplateOut"][];
        };
        /** TestOut */
        TestOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Seed */
            seed: number;
            /** Total Minutes */
            total_minutes: number;
            /** Questions */
            questions: components["schemas"]["PickOut"][];
        };
        /** TestRow */
        TestRow: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Seed */
            seed: number;
        };
        /** TransferOwnership */
        TransferOwnership: {
            /**
             * Expected Owner Membership Id
             * Format: uuid
             * @description The Owner the screen showed. If ownership has moved since, nothing changes.
             */
            expected_owner_membership_id: string;
            /**
             * New Owner Membership Id
             * Format: uuid
             * @description An active admin of this coaching, who becomes the Owner.
             */
            new_owner_membership_id: string;
        };
        /**
         * TranslationOfOut
         * @description Set on a question that was made by translating another one.
         */
        TranslationOfOut: {
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Source Code */
            source_code: string;
            /**
             * Source Version Number
             * @description The version of the source that was translated.
             */
            source_version_number: number;
            /** Language */
            language: string;
            /**
             * Source Updated
             * @description The source has published a newer version since this was translated (D-13).
             */
            source_updated: boolean;
        };
        /** TrendCount */
        TrendCount: {
            /** Year */
            year: number;
            /** Questions */
            questions: number;
        };
        /** TrendWeight */
        TrendWeight: {
            /**
             * Id
             * @description Null for the questions with no such label.
             */
            id: string | null;
            /** Name */
            name: string | null;
            /**
             * Counts
             * @description Only the years in which it appeared.
             */
            counts: components["schemas"]["TrendCount"][];
        };
        /** TrendYear */
        TrendYear: {
            /** Year */
            year: number;
            /**
             * Questions
             * @description Past-year questions of that year counted here.
             */
            questions: number;
        };
        /** TrendsOut */
        TrendsOut: {
            /** Years */
            years: components["schemas"]["TrendYear"][];
            /**
             * Chapters
             * @description The heaviest first.
             */
            chapters: components["schemas"]["TrendWeight"][];
            /**
             * Concepts
             * @description By main concept, the heaviest first.
             */
            concepts: components["schemas"]["TrendWeight"][];
            /**
             * Language
             * @description The one language counted.
             */
            language: string | null;
            /**
             * Languages
             * @description Every language these past papers are stored in.
             */
            languages: string[];
        };
        /** UnreadCount */
        UnreadCount: {
            /** Count */
            count: number;
        };
        /** UpdateConcept */
        UpdateConcept: {
            /** Name */
            name?: string | null;
            /**
             * Labels
             * @description Replaces all the other-language names when sent.
             */
            labels?: {
                [key: string]: string;
            } | null;
            /**
             * Aliases
             * @description Replaces all the aliases when sent.
             */
            aliases?: string[] | null;
        };
        /** UpdateExam */
        UpdateExam: {
            /** Name */
            name?: string | null;
            /**
             * Short Code
             * @description Send null to remove the short code; leave it out to keep it.
             */
            short_code?: string | null;
        };
        /** UpdateModel */
        UpdateModel: {
            /**
             * Enabled
             * @description Offer the model to faculty (true) or stop offering it (false).
             */
            enabled?: boolean | null;
            overlay?: components["schemas"]["OverlayIn"] | null;
        };
        /** UpdateNode */
        UpdateNode: {
            /** Name */
            name?: string | null;
            /**
             * Labels
             * @description Replaces all the other-language names when sent.
             */
            labels?: {
                [key: string]: string;
            } | null;
            /** Sort Order */
            sort_order?: number | null;
        };
        /**
         * UpdateOrganization
         * @description Only the fields sent are changed.
         */
        UpdateOrganization: {
            /** Display Name */
            display_name?: string | null;
            /** Timezone */
            timezone?: string | null;
        };
        /** UpdateSource */
        UpdateSource: {
            /**
             * Name
             * @description The kind never changes.
             */
            name?: string | null;
        };
        /** UsageListOut */
        UsageListOut: {
            /** Period */
            period: string;
            /** Data */
            data: components["schemas"]["PersonUsageOut"][];
        };
        /** UsageOut */
        UsageOut: {
            /**
             * Period
             * @description The month, `YYYY-MM`, in India time.
             */
            period: string;
            /**
             * Spent Usd
             * @description What providers billed (and what is reserved for runs in progress).
             */
            spent_usd: string;
            /**
             * Spent Inr
             * @description The same in rupees, at the rate in force when each cost was recorded.
             */
            spent_inr: string;
            /**
             * Limit Inr
             * @description The person's monthly budget (their own, else the coaching's default); null = none.
             */
            limit_inr: string | null;
            /**
             * Remaining Inr
             * @description What is left of the budget; null when there is no limit or no rate.
             */
            remaining_inr: string | null;
            /**
             * State
             * @description `WARNING` from 80 % of the budget, `REACHED` at 100 % (new runs are refused), `OFF` when a budget is set but no dollar-to-rupee rate has been entered.
             * @enum {string}
             */
            state: "NO_LIMIT" | "OK" | "WARNING" | "REACHED" | "OFF";
        };
        /** UseKey */
        UseKey: {
            /**
             * Include Solution
             * @description Also copy the key's solution into the question.
             * @default false
             */
            include_solution: boolean;
        };
        /** UseKeysIn */
        UseKeysIn: {
            /**
             * Dry Run
             * @description True (the default) only says what would change. Send false to do it.
             * @default true
             */
            dry_run: boolean;
            /**
             * Include Solution
             * @default false
             */
            include_solution: boolean;
        };
        /** ValidateIn */
        ValidateIn: {
            operation: components["schemas"]["Operation"];
            /** Instructions */
            instructions: string;
        };
        /** ValidateOut */
        ValidateOut: {
            /** Ok */
            ok: boolean;
            /** Problems */
            problems: components["schemas"]["ProblemOut"][];
        };
        /** VariantEstimate */
        VariantEstimate: {
            /** Variants */
            variants: number;
            /**
             * Estimate Usd
             * @description The most it could cost, US dollars (each variant's longest allowed answer); null when the model's price is unknown.
             */
            estimate_usd: string | null;
            /** @description The request started; null on a dry run. */
            request: components["schemas"]["VariantRequestOut"] | null;
        };
        /** VariantGroup */
        VariantGroup: {
            /** Count */
            count: number;
            /**
             * Question Type
             * @description The format; omitted means the source's.
             */
            question_type?: string | null;
            /**
             * Difficulty
             * @description Omitted means the source's.
             */
            difficulty?: number | null;
        };
        /**
         * VariantItemOut
         * @description A question made as a variant of the one asked about.
         */
        VariantItemOut: {
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Code */
            code: string;
            /** Source Version Number */
            source_version_number: number;
        };
        /**
         * VariantOfOut
         * @description Set on a question that was made as a variant of another (M11, H-11).
         */
        VariantOfOut: {
            /**
             * Source Id
             * Format: uuid
             */
            source_id: string;
            /** Source Code */
            source_code: string;
            /**
             * Source Version Number
             * @description The version of the source it was made from.
             */
            source_version_number: number;
            /**
             * Source Updated
             * @description The source has published a newer version since this variant was made.
             */
            source_updated: boolean;
        };
        /** VariantOut */
        VariantOut: {
            /** Item No */
            item_no: number;
            /** Question Type */
            question_type: string;
            /** Difficulty */
            difficulty: number | null;
            /**
             * State
             * @enum {string}
             */
            state: "PENDING" | "RUNNING" | "PROPOSED" | "DROPPED" | "FAILED" | "APPLIED";
            /**
             * Reason
             * @description Why it was dropped or failed, as a code.
             */
            reason: string | null;
            /**
             * Content
             * @description The proposed question (labels copied from the source); null until proposed.
             */
            content: {
                [key: string]: unknown;
            } | null;
            /** Cost Usd */
            cost_usd: string | null;
            /** Created Question Id */
            created_question_id: string | null;
        };
        /** VariantRequestOut */
        VariantRequestOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Question Id
             * Format: uuid
             */
            question_id: string;
            /** Source Version Number */
            source_version_number: number;
            /**
             * State
             * @enum {string}
             */
            state: "QUEUED" | "RUNNING" | "DONE" | "PARTIAL" | "FAILED" | "CANCELLED";
            /** Instruction */
            instruction: string;
            /** Proposed */
            proposed: number;
            /**
             * Dropped
             * @description How many were dropped, by reason.
             */
            dropped: {
                [key: string]: number;
            };
            /** Cost Usd */
            cost_usd: string;
            /**
             * Error Code
             * @description Why the request stopped early, if it did.
             */
            error_code: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Variants */
            variants: components["schemas"]["VariantOut"][];
        };
        /** VerifyRequest */
        VerifyRequest: {
            /**
             * Code
             * @description The 6-digit code.
             */
            code?: string | null;
            /**
             * Recovery Code
             * @description A recovery code, instead of a 6-digit code.
             */
            recovery_code?: string | null;
        };
        /** VerifyResponse */
        VerifyResponse: {
            /**
             * Recovery Remaining
             * @description Recovery codes left after this sign-in.
             */
            recovery_remaining: number;
        };
        /** VersionOut */
        VersionOut: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Version No */
            version_no: number;
            /** Change Note */
            change_note: string;
            /** Author Id */
            author_id: string | null;
            /** Author Name */
            author_name: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Temperature */
            temperature: string | null;
            /** Content Hash */
            content_hash: string;
            /**
             * Template Id
             * Format: uuid
             */
            template_id: string;
            /**
             * Instructions
             * @description The editable part: plain text with `{{placeholders}}`.
             */
            instructions: string;
            operation: components["schemas"]["Operation"];
            scope: components["schemas"]["Scope"];
            /** Is Active */
            is_active: boolean;
        };
        /** VersionSummary */
        VersionSummary: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Version No */
            version_no: number;
            /** Change Note */
            change_note: string;
            /** Author Id */
            author_id: string | null;
            /** Author Name */
            author_name: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Temperature */
            temperature: string | null;
            /** Content Hash */
            content_hash: string;
        };
        /** VersionsOut */
        VersionsOut: {
            /** Data */
            data: components["schemas"]["VersionSummary"][];
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    live_health_live_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LiveStatus"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    ready_health_ready_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadyStatus"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not ready */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReadyStatus"];
                };
            };
        };
    };
    login_api_v1_auth_login_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoginRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginResponse"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Email or password is incorrect (one message for all cases) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many attempts; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    redeem_link_api_v1_auth_links_redeem_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RedeemLinkRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginResponse"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The link is unknown, used, replaced, expired, or its membership or coaching is no longer active (`LINK_INVALID`, one message for all cases) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many attempts; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    logout_api_v1_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    me_api_v1_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    auth_methods_api_v1_auth_methods_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AuthMethods"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_google_api_v1_auth_google_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GoogleStartRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoogleStartResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Google sign-in is not set up on this server (`GOOGLE_DISABLED`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `return_origin` is not an allowed web address (`RETURN_ORIGIN_NOT_ALLOWED`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many attempts; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_google_activation_api_v1_auth_google_start_activation_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GoogleActivationStartRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoogleStartResponse"];
                };
            };
            /** @description The activation link is unknown, used, replaced, expired, or its membership or coaching is no longer active (`LINK_INVALID`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Google sign-in is not set up on this server (`GOOGLE_DISABLED`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `return_origin` is not an allowed web address (`RETURN_ORIGIN_NOT_ALLOWED`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many attempts; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_google_link_api_v1_auth_google_start_link_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GoogleLinkStartRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoogleStartResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The password is incorrect (`PASSWORD_INCORRECT`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Google sign-in is not set up on this server (`GOOGLE_DISABLED`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A Google account is already linked (`ALREADY_LINKED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `return_origin` is not an allowed web address (`RETURN_ORIGIN_NOT_ALLOWED`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many attempts; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    unlink_google_api_v1_auth_google_unlink_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No Google account is linked (`GOOGLE_NOT_LINKED`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Google is the only way to sign in; a password must remain (`NO_OTHER_LOGIN_METHOD`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    my_login_methods_api_v1_me_login_methods_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoginMethods"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    google_callback_api_v1_auth_google_callback_get: {
        parameters: {
            query?: {
                code?: string | null;
                state?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Redirect to the home page, to `/profile?google=linked`, or to the failure address */
            303: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_status_api_v1_auth_2fa_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SecondFactorStatus"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a platform admin */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    enrol_api_v1_auth_2fa_enrol_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EnrolmentStart"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a platform admin */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already set up (`SECOND_FACTOR_ALREADY_ENROLLED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The server has no master key (`SECOND_FACTOR_UNAVAILABLE`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    confirm_api_v1_auth_2fa_confirm_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConfirmEnrolmentRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecoveryCodes"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a platform admin */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Nothing to confirm (`SECOND_FACTOR_NOT_STARTED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The code is wrong (`SECOND_FACTOR_CODE_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many wrong codes; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The server has no master key (`SECOND_FACTOR_UNAVAILABLE`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    verify_api_v1_auth_2fa_verify_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["VerifyRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VerifyResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a platform admin */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not set up yet, or already verified */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The code is wrong (`SECOND_FACTOR_CODE_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many wrong codes; see the Retry-After header */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The server has no master key (`SECOND_FACTOR_UNAVAILABLE`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    new_recovery_codes_api_v1_auth_2fa_recovery_codes_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RecoveryCodes"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a platform admin */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not set up (`SECOND_FACTOR_NOT_ENROLLED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_audit_events_api_v1_audit_events_get: {
        parameters: {
            query?: {
                limit?: number;
                cursor?: string | null;
                entity_type?: string | null;
                entity_id?: string | null;
                actor_user_id?: string | null;
                /** @description Events at or after this time (with time zone). */
                since?: string | null;
                /** @description Events before this time (with time zone). */
                until?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AuditEventPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins may read it (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_organizations_api_v1_platform_organizations_get: {
        parameters: {
            query?: {
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_organization_api_v1_platform_organizations_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateOrganization"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CreatedOrganization"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Owner's email already has an account (`EMAIL_TAKEN`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_organization_api_v1_platform_organizations__organization_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                organization_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_organization_api_v1_platform_organizations__organization_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                organization_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateOrganization"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    suspend_organization_api_v1_platform_organizations__organization_id__suspend_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                organization_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reactivate_organization_api_v1_platform_organizations__organization_id__reactivate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                organization_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrganizationOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_acting_api_v1_platform_acting_organization_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ActIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    stop_acting_api_v1_platform_acting_organization_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only platform admins may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_members_api_v1_members_get: {
        parameters: {
            query?: {
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MemberPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_member_api_v1_members__membership_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MemberOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    invite_member_api_v1_members_invitations_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InviteMember"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InvitedMember"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The email already has an account, in any coaching (`EMAIL_TAKEN`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    new_activation_link_api_v1_members__membership_id__activation_link_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountLinkOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Wrong kind of link for this account (`ALREADY_ACTIVATED` or `NOT_ACTIVATED`), the account is disabled (`ACCOUNT_DISABLED`), or they are no longer a member (`MEMBER_REMOVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    new_reset_link_api_v1_members__membership_id__reset_link_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountLinkOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Wrong kind of link for this account (`ALREADY_ACTIVATED` or `NOT_ACTIVATED`), the account is disabled (`ACCOUNT_DISABLED`), or they are no longer a member (`MEMBER_REMOVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    set_grants_api_v1_members__membership_id__grants_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SetGrants"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MemberOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The member is not faculty (`NOT_FACULTY`), or no longer a member (`MEMBER_REMOVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    change_role_api_v1_members__membership_id__change_role_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ChangeRole"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MemberOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The person was already removed (`MEMBER_REMOVED`), their role is not the one you named (`ROLE_CHANGED`), or they are the Owner (`LAST_OWNER`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    remove_member_api_v1_members__membership_id__remove_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                membership_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RemoveMember"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MemberOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The person was already removed (`MEMBER_REMOVED`), their role is not the one you named (`ROLE_CHANGED`), or they are the Owner (`LAST_OWNER`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    transfer_ownership_api_v1_organization_transfer_ownership_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TransferOwnership"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OwnershipTransferred"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner may do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Owner is someone else now (`OWNER_CHANGED`), or the new Owner is not an active admin (`INVALID_NEW_OWNER`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since your read (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The If-Match header is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_languages_api_v1_languages_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LanguageOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_bloom_levels_api_v1_catalogues_bloom_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BloomLevelOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    difficulty_guide_api_v1_catalogues_difficulty_guide_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DifficultyLevelOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_nodes_api_v1_taxonomy_nodes_get: {
        parameters: {
            query?: {
                kind?: ("CLASS" | "SUBJECT" | "CHAPTER" | "TOPIC" | "SUBTOPIC") | null;
                parent_id?: string | null;
                state?: ("ACTIVE" | "DEPRECATED") | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodePage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_node_api_v1_taxonomy_nodes_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateNode"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodeOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A sibling has this name (`DUPLICATE_NAME`), the parent is retired (`PARENT_DEPRECATED`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Wrong kind of parent (`HIERARCHY_INVALID`) or a name that is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_node_api_v1_taxonomy_nodes__node_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                node_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodeOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_node_api_v1_taxonomy_nodes__node_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                node_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateNode"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodeOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A sibling has this name (`DUPLICATE_NAME`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    deprecate_node_api_v1_taxonomy_nodes__node_id__deprecate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                node_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodeOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    restore_node_api_v1_taxonomy_nodes__node_id__restore_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                node_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NodeOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Its parent is retired; restore that first (`PARENT_DEPRECATED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    upload_image_api_v1_assets_images_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/octet-stream": string;
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssetOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description More than 10 MB or 40 megapixels (`IMAGE_TOO_LARGE`) */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a PNG, JPEG or WebP picture that can be read (`IMAGE_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many uploads, or the server is busy (`RATE_LIMITED`) */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_asset_api_v1_assets__asset_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssetOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such picture in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_content_api_v1_assets__asset_id__content_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                    "image/png": unknown;
                    "image/jpeg": unknown;
                    "image/webp": unknown;
                };
            };
            /** @description The browser's copy is still the current one */
            304: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such picture in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_concepts_api_v1_taxonomy_concepts_get: {
        parameters: {
            query?: {
                subject_id?: string | null;
                state?: ("ACTIVE" | "DEPRECATED") | null;
                q?: string | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptPage"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A name or alias is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_concept_api_v1_taxonomy_concepts_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateConcept"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such subject in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A name or alias is taken in this subject (`DUPLICATE_NAME`), the subject is retired (`PARENT_DEPRECATED`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The parent is not a subject (`HIERARCHY_INVALID`), or a name or alias is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_concept_api_v1_taxonomy_concepts__concept_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such concept (or subject) in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_concept_api_v1_taxonomy_concepts__concept_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateConcept"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such concept (or subject) in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A name or alias is taken in this subject (`DUPLICATE_NAME`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A name or alias is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    deprecate_concept_api_v1_taxonomy_concepts__concept_id__deprecate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such concept (or subject) in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    restore_concept_api_v1_taxonomy_concepts__concept_id__restore_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such concept (or subject) in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Its subject is retired; restore that first (`PARENT_DEPRECATED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    concept_links_api_v1_taxonomy_concepts__concept_id__links_get: {
        parameters: {
            query?: {
                depth?: number;
            };
            header?: never;
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Neighbourhood"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_links_api_v1_taxonomy_concept_links_get: {
        parameters: {
            query?: {
                state?: ("PROPOSED" | "APPROVED" | "REJECTED") | null;
                subject_id?: string | null;
                concept_id?: string | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    add_link_api_v1_taxonomy_concept_links_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateLink"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description It would make a loop (`CONCEPT_LINK_CYCLE`), a concept is retired (`CONCEPT_NOT_ACTIVE`), a limit is reached (`CONCEPT_LINK_LIMIT`), the pair is already linked (`CONCEPT_LINK_EXISTS`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A concept linked to itself (`CONCEPT_LINK_SELF`), or two concepts of different subjects (`CONCEPT_LINK_DISCIPLINE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    approve_link_api_v1_taxonomy_concept_links__link_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                link_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description It would make a loop (`CONCEPT_LINK_CYCLE`), a concept is retired (`CONCEPT_NOT_ACTIVE`), a limit is reached (`CONCEPT_LINK_LIMIT`), the pair is already linked (`CONCEPT_LINK_EXISTS`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A concept linked to itself (`CONCEPT_LINK_SELF`), or two concepts of different subjects (`CONCEPT_LINK_DISCIPLINE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reject_link_api_v1_taxonomy_concept_links__link_id__reject_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                link_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    preview_merge_api_v1_taxonomy_concepts__concept_id__merge_preview_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MergeConcept"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MergeReport"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description One of the concepts is retired (`CONCEPT_NOT_ACTIVE`) or already merged (`CONCEPT_MERGED`), the target would have more than 10 aliases (`CONCEPT_MERGE_ALIASES`), or moving the links would make a loop (`CONCEPT_LINK_CYCLE`) or pass a limit (`CONCEPT_LINK_LIMIT`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A concept cannot be merged into itself (`CONCEPT_MERGE_SELF`), or the two are in different subjects (`CONCEPT_MERGE_SUBJECT`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    merge_concept_api_v1_taxonomy_concepts__concept_id__merge_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                concept_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MergeConcept"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MergeResult"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such link or concept in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description One of the concepts is retired (`CONCEPT_NOT_ACTIVE`) or already merged (`CONCEPT_MERGED`), the target would have more than 10 aliases (`CONCEPT_MERGE_ALIASES`), or moving the links would make a loop (`CONCEPT_LINK_CYCLE`) or pass a limit (`CONCEPT_LINK_LIMIT`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A concept cannot be merged into itself (`CONCEPT_MERGE_SELF`), or the two are in different subjects (`CONCEPT_MERGE_SUBJECT`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_runs_api_v1_taxonomy_concept_link_runs_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkRunList"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_run_api_v1_taxonomy_concept_link_runs_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StartLinkRun"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkRunEstimate"] | components["schemas"]["LinkRunOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such run, subject or model in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A run is already going for this subject (`CONCEPT_LINK_RUN_ACTIVE`), the model or key cannot be used (`AI_MODEL_DISABLED`, `AI_KEY_MISSING`...), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The subject has no active concepts (`CONCEPT_RUN_EMPTY`) or too many (`CONCEPT_RUN_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_run_api_v1_taxonomy_concept_link_runs__run_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkRunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such run, subject or model in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_run_api_v1_taxonomy_concept_link_runs__run_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LinkRunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such run, subject or model in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The run has already finished (`CONCEPT_LINK_RUN_FINISHED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    import_template_api_v1_taxonomy_import_template_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                    "text/csv": unknown;
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_import_api_v1_taxonomy_imports_post: {
        parameters: {
            query: {
                file_name: string;
            };
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/octet-stream": string;
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ImportOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Idempotency-Key was used for a different file (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The file cannot be read (`IMPORT_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many uploads in a short time, or the server is busy reading other files; see the Retry-After header (`RATE_LIMITED`) */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_starter_syllabuses_api_v1_taxonomy_starter_syllabuses_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StarterSyllabusOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_starter_import_api_v1_taxonomy_starter_syllabuses__key__imports_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path: {
                key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ImportOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such starter syllabus (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Idempotency-Key was used for a different file (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many uploads in a short time, or the server is busy reading other files; see the Retry-After header (`RATE_LIMITED`) */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_import_api_v1_taxonomy_imports__import_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                import_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ImportOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such import in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The preview was kept too long and its rows are gone; upload the file again (`IMPORT_EXPIRED`) */
            410: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_import_rows_api_v1_taxonomy_imports__import_id__rows_get: {
        parameters: {
            query?: {
                status?: ("NEW" | "CHANGED" | "UNCHANGED" | "ERROR") | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path: {
                import_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ImportRowPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such import in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The preview was kept too long and its rows are gone; upload the file again (`IMPORT_EXPIRED`) */
            410: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    apply_import_api_v1_taxonomy_imports__import_id__apply_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                import_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ImportOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such import in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The syllabus changed after the preview (`IMPORT_STALE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The preview was kept too long and its rows are gone; upload the file again (`IMPORT_EXPIRED`) */
            410: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not applicable: error rows, nothing to do, too many (`IMPORT_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_exams_api_v1_exams_get: {
        parameters: {
            query?: {
                state?: ("ACTIVE" | "DEPRECATED") | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_exam_api_v1_exams_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateExam"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Another item has this name (`DUPLICATE_NAME`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_exam_api_v1_exams__exam_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                exam_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_exam_api_v1_exams__exam_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                exam_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateExam"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Another item has this name (`DUPLICATE_NAME`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    deprecate_exam_api_v1_exams__exam_id__deprecate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                exam_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    restore_exam_api_v1_exams__exam_id__restore_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                exam_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExamOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_sources_api_v1_sources_get: {
        parameters: {
            query?: {
                kind?: ("BOOK" | "MODULE" | "TEST_SERIES" | "PYQ_PAPER" | "OTHER") | null;
                state?: ("ACTIVE" | "DEPRECATED") | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourcePage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_source_api_v1_sources_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateSource"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Another item has this name (`DUPLICATE_NAME`), or the Idempotency-Key was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_source_api_v1_sources__source_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                source_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_source_api_v1_sources__source_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                source_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateSource"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Another item has this name (`DUPLICATE_NAME`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is too long once normalised for comparing (`NAME_TOO_LONG`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    deprecate_source_api_v1_sources__source_id__deprecate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                source_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    restore_source_api_v1_sources__source_id__restore_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                source_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourceOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such item in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed by someone else since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    bulk_label_questions_api_v1_questions_bulk_labels_post: {
        parameters: {
            query?: {
                /** @description Only say what would happen; change nothing. */
                dry_run?: boolean;
            };
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkLabelsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkActionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The `Idempotency-Key` was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    bulk_submit_questions_api_v1_questions_bulk_submit_post: {
        parameters: {
            query?: {
                /** @description Only say what would happen; change nothing. */
                dry_run?: boolean;
            };
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkActionIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkActionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The `Idempotency-Key` was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    bulk_archive_questions_api_v1_questions_bulk_archive_post: {
        parameters: {
            query?: {
                /** @description Only say what would happen; change nothing. */
                dry_run?: boolean;
            };
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkActionIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkActionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The `Idempotency-Key` was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    bulk_restore_questions_api_v1_questions_bulk_restore_post: {
        parameters: {
            query?: {
                /** @description Only say what would happen; change nothing. */
                dry_run?: boolean;
            };
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BulkActionIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BulkActionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The `Idempotency-Key` was used for a different request (`IDEMPOTENCY_KEY_REUSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    export_qbg_api_v1_questions_export_qbg_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ExportIn"];
            };
        };
        responses: {
            /** @description The page */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/html": unknown;
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A question or picture was not found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `EXPORT_REFUSED`: `details.problems` says which question and why */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_questions_api_v1_questions_get: {
        parameters: {
            query?: {
                mine?: boolean;
                archived?: boolean;
                limit?: number;
                cursor?: string | null;
                /** @description `key:value`; repeat to narrow. Admins only (L-02) */
                extra?: string[] | null;
                /** @description The question has this extra */
                has_extra?: string[] | null;
                /** @description The flag is set (open or not) */
                flag?: string[] | null;
                /** @description The flag is not set */
                no_flag?: string[] | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_question_api_v1_questions_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreateQuestion"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Idempotency-Key was used for a different request */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too large (`CONTENT_TOO_LARGE`) or not plain data (`CONTENT_NOT_JSON`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_as_variant_api_v1_questions__question_id__variant_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["CreateQuestion"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Invalid request shape (MALFORMED_REQUEST) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Sign in first (UNAUTHENTICATED) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Different source or body for this key (IDEMPOTENCY_KEY_REUSED) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unstorable content (CONTENT_TOO_LARGE, CONTENT_NOT_JSON) or invalid registered label (EXTRA_VALUE_INVALID) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_question_by_code_api_v1_questions_by_code__code__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a code (`INVALID_CODE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_question_api_v1_questions__question_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_family_api_v1_questions__question_id__family_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FamilyOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_variants_api_v1_questions__question_id__variants_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VariantItemOut"][];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_working_revision_api_v1_questions__question_id__working_revision_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveQuestion"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question is archived (`QUESTION_ARCHIVED`), or it is in review or published, so its content cannot be changed (`QUESTION_NOT_EDITABLE`; withdraw it first) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_checkpoint_api_v1_questions__question_id__checkpoints_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question is archived (`QUESTION_ARCHIVED`), or it is in review or published, so its content cannot be changed (`QUESTION_NOT_EDITABLE`; withdraw it first) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_revisions_api_v1_questions__question_id__revisions_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RevisionList"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_revision_api_v1_questions__question_id__revisions__number__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
                number: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RevisionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    archive_question_api_v1_questions__question_id__archive_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    restore_question_api_v1_questions__question_id__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    submit_question_api_v1_questions__question_id__submit_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question has mistakes (`QUESTION_HAS_ERRORS`, with the findings) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    withdraw_question_api_v1_questions__question_id__withdraw_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    return_question_api_v1_questions__question_id__return_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReturnIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No reason, or a note under 10 characters (`RETURN_REASON_REQUIRED`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    pass_qc_question_api_v1_questions__question_id__pass_qc_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The publication checklist is not met (`PUBLICATION_CHECKLIST_FAILED`): `details.findings` lists every `error` and `incomplete` item */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    approve_question_api_v1_questions__question_id__approve_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The publication checklist is not met (`PUBLICATION_CHECKLIST_FAILED`): `details.findings` lists every `error` and `incomplete` item */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    publish_question_api_v1_questions__question_id__publish_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question's state does not allow this step (`WORKFLOW_STEP_INVALID`, with `details.state` and `details.allowed`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The publication checklist is not met (`PUBLICATION_CHECKLIST_FAILED`): `details.findings` lists every `error` and `incomplete` item */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_correction_question_api_v1_questions__question_id__start_correction_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question is not published (`WORKFLOW_STEP_INVALID`), a correction is already open (`CORRECTION_ALREADY_OPEN`), or it is archived (`QUESTION_ARCHIVED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_history_api_v1_questions__question_id__history_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HistoryOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question, or no such text of it, that you may read. A question or correction that is still someone else's draft is also 404 (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_diff_api_v1_questions__question_id__diff_get: {
        parameters: {
            query: {
                /** @description The older text. */
                from: string;
                /** @description The newer text. */
                to: string;
            };
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DiffOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question, or no such text of it, that you may read. A question or correction that is still someone else's draft is also 404 (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_extras_api_v1_questions__question_id__extras_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExtrasOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question in this coaching, or no such extra (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key (`EXTRA_KEY_INVALID`), a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB (`EXTRA_VALUE_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_extra_api_v1_questions__question_id__extras__key__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
                key: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ExtraIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ExtraOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question in this coaching, or no such extra (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key (`EXTRA_KEY_INVALID`), a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB (`EXTRA_VALUE_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_extra_api_v1_questions__question_id__extras__key__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
                key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question in this coaching, or no such extra (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key (`EXTRA_KEY_INVALID`), a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB (`EXTRA_VALUE_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_by_filter_api_v1_question_extras_delete_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DeleteByFilterIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeleteByFilterOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question in this coaching, or no such extra (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The count changed (`EXTRA_COUNT_MISMATCH`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key (`EXTRA_KEY_INVALID`), a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB (`EXTRA_VALUE_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    registry_api_v1_question_extras_registry_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RegistryOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    used_tags_api_v1_question_extras_tags_get: {
        parameters: {
            query: {
                key: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TagsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only admins and the Owner may read or change extras (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question in this coaching, or no such extra (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key (`EXTRA_KEY_INVALID`), a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB (`EXTRA_VALUE_TOO_LARGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_duplicates_api_v1_questions__question_id__duplicates_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DuplicatesOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question that you may open (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The check took too long and was stopped (`SEARCH_TIMED_OUT`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    decide_duplicate_api_v1_questions__question_id__duplicates_decisions_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DecideDuplicate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DecisionOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not decide this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question, or other question, that you may open */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question is published (`DUPLICATE_DECISION_CLOSED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The same question, an empty question, or no note */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_passages_api_v1_passages_get: {
        parameters: {
            query?: {
                mine?: boolean;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassagePage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_passage_api_v1_passages_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description Any unique string (e.g. a UUID). Retrying with the same key never creates twice. */
                "Idempotency-Key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CreatePassage"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The Idempotency-Key was used for a different request */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too large (`CONTENT_TOO_LARGE`) or not plain data (`CONTENT_NOT_JSON`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_passage_api_v1_passages__passage_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                passage_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such passage that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_working_revision_api_v1_passages__passage_id__working_revision_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                passage_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SavePassage"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such passage that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_checkpoint_api_v1_passages__passage_id__checkpoints_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                passage_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such passage that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_revisions_api_v1_passages__passage_id__revisions_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                passage_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageRevisionList"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such passage that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_children_api_v1_passages__passage_id__children_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                passage_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageChildList"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such passage that you may open. Someone else's draft is also 404, so its existence is not given away (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_checkpoint_api_v1_passage_revisions__revision_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                revision_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PassageRevisionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such checkpoint in your coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_answer_rules_api_v1_settings_answer_rules_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnswerRulesOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_answer_rules_api_v1_settings_answer_rules_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveAnswerRules"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnswerRulesOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Some limits cannot be used; `details.problems` lists them */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_review_settings_api_v1_settings_review_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewSettingsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_review_settings_api_v1_settings_review_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveReviewSettings"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewSettingsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too few reviewers to turn it on (`REVIEW_SETTING_WOULD_BLOCK`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it; reload (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_template_api_v1_questions__question_id__template_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NumericTemplateOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or template */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `TEMPLATE_INVALID`: the message says what to fix */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_template_api_v1_questions__question_id__template_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NumericTemplateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NumericTemplateOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or template */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `TEMPLATE_INVALID`: the message says what to fix */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    make_versions_api_v1_questions__question_id__template_versions_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GenerateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NumericVersionsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or template */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `TEMPLATE_INVALID`: the message says what to fix */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    from_mathml_api_v1_equations_from_mathml_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MathmlIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LatexOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not write questions (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not MathML, too long or too complicated (`MATHML_INVALID`), or it uses a part that is not converted yet (`MATHML_NOT_SUPPORTED`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_notifications_api_v1_notifications_get: {
        parameters: {
            query?: {
                /** @description Only the ones not yet read. */
                unread?: boolean;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NotificationPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    unread_count_api_v1_notifications_unread_count_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UnreadCount"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_all_api_v1_notifications_read_all_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MarkedRead"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_one_api_v1_notifications__notification_id__read_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                notification_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NotificationOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not yours, or it does not exist (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_bank_api_v1_bank_questions_get: {
        parameters: {
            query?: {
                class_id?: string[] | null;
                subject_id?: string[] | null;
                chapter_id?: string[] | null;
                topic_id?: string[] | null;
                /** @description The main concept or any of the other concepts. */
                concept_id?: string[] | null;
                difficulty?: number[] | null;
                bloom_level?: string[] | null;
                question_type?: string[] | null;
                language?: string[] | null;
                exam_id?: string[] | null;
                exam_year?: number[] | null;
                state?: string[] | null;
                author_id?: string[] | null;
                is_pyq?: boolean | null;
                has_solution?: boolean | null;
                has_video?: boolean | null;
                option_count?: number[] | null;
                statement_count?: number[] | null;
                list_rows?: number[] | null;
                list_cols?: number[] | null;
                has_picture?: boolean | null;
                char_count_min?: number | null;
                char_count_max?: number | null;
                has_variants?: boolean | null;
                has_translation?: string | null;
                family_size_min?: number | null;
                origin?: ("ORIGINAL" | "MODIFIED" | "VARIANT" | "TRANSLATION")[] | null;
                /** @description `key:value` of a label or note (admins only). */
                extra?: string[] | null;
                /** @description The question has this extra (admins only). */
                has_extra?: string[] | null;
                /** @description The flag is set, open or not (admins only). */
                flag?: string[] | null;
                /** @description The flag is not set (admins only). */
                no_flag?: string[] | null;
                /** @description List the archive instead. */
                archived?: boolean;
                /** @description Words to search for in the stem, options and solution. Quotes match a phrase, `-word` leaves a word out. Results are ranked, exact words first, then close words (typos); there is no next page, so give `limit` up to 100 and narrow with filters. Cannot be combined with `cursor`. */
                q?: string | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BankPage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many searches (`RATE_LIMITED`) */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The search took too long and was stopped (`SEARCH_TIMED_OUT`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    find_similar_api_v1_bank_similar_get: {
        parameters: {
            query: {
                /** @description The question to start from. */
                master_id: string;
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SimilarOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `FIND_SIMILAR_OFF` or `EMBEDDING_NOT_READY` */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The search took too long and was stopped (`SEARCH_TIMED_OUT`) */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_by_code_api_v1_bank_questions_by_code__code__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BankItem"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a code (`INVALID_CODE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    past_paper_trends_api_v1_bank_trends_get: {
        parameters: {
            query: {
                exam_id: string;
                subject_id?: string | null;
                language?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TrendsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    coverage_map_api_v1_bank_coverage_get: {
        parameters: {
            query: {
                subject_id: string;
                language?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CoverageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such subject */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    concept_counts_api_v1_bank_concept_counts_get: {
        parameters: {
            query: {
                subject_id: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConceptCounts"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_bank_flags_api_v1_bank_flags_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BankFlags"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the bank (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_queue_api_v1_review_queue_get: {
        parameters: {
            query?: {
                state?: components["schemas"]["QueueState"] | null;
                subject_id?: string | null;
                chapter_id?: string | null;
                author_id?: string | null;
                /** @description A language code such as `en` or `hi`. */
                language?: string | null;
                /** @description Only what has waited at least this many days. */
                older_than_days?: number | null;
                /** @description Only your own subjects; everything if you have none (Q-07). */
                mine?: boolean;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QueuePage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You hold no review grant (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_counts_api_v1_review_queue_counts_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QueueCounts"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You hold no review grant (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_reviewers_api_v1_review_reviewers_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReviewersOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_subjects_api_v1_review_reviewers__user_id__subjects_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewerSubjectsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member or subject */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_keys_api_v1_ai_keys_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KeysOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    set_key_api_v1_ai_keys__provider__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                provider: components["schemas"]["Provider"];
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SetKey"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProviderKeyOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The server has no master encryption key (`AI_NOT_CONFIGURED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Does not look like an API key (`AI_KEY_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_key_api_v1_ai_keys__provider__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                provider: components["schemas"]["Provider"];
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No key is stored for that provider (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_models_api_v1_ai_models_get: {
        parameters: {
            query?: {
                provider?: components["schemas"]["Provider"] | null;
                enabled?: boolean | null;
                available?: boolean | null;
                kind?: components["schemas"]["ModelKind"] | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ModelsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    refresh_models_api_v1_ai_models_refresh_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RefreshIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RefreshOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No key is stored for that provider (`AI_KEY_MISSING`), or the server has no master encryption key (`AI_NOT_CONFIGURED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    update_model_api_v1_ai_models__model_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                model_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UpdateModel"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ModelOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such model (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The provider no longer lists it (`AI_MODEL_UNAVAILABLE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_settings_api_v1_ai_settings_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SettingsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_settings_api_v1_ai_settings_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveSettings"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SettingsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_operations_api_v1_ai_operations_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OperationsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_operation_api_v1_ai_operations__operation__put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                operation: components["schemas"]["Operation"];
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveOperation"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OperationOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A model is not enabled (`AI_MODEL_NOT_ENABLED`), no longer listed (`AI_MODEL_UNAVAILABLE`), cannot return JSON (`AI_MODEL_NO_JSON`), or is not set up for Economy (`AI_ECONOMY_UNAVAILABLE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A model is unknown or repeated, or too many fallbacks */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_budgets_api_v1_ai_budgets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BudgetsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_budget_api_v1_ai_budgets__user_id__put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveBudget"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BudgetOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_budget_api_v1_ai_budgets__user_id__delete: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                user_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description This member has no budget of their own (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_embedding_api_v1_ai_embedding_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EmbeddingOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_embedding_api_v1_ai_embedding_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveEmbedding"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EmbeddingOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `AI_KEY_MISSING`, `AI_MODEL_NOT_EMBEDDING`, `AI_MODEL_NOT_ENABLED` or `AI_MODEL_UNAVAILABLE` */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_embeddings_api_v1_ai_embedding_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EmbeddingsDeleted"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Find similar is still on (`EMBEDDING_STILL_ON`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_backfill_api_v1_ai_embedding_backfill_post: {
        parameters: {
            query?: {
                /** @description Only show the cost. */
                dry_run?: boolean;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BackfillOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Find similar is off (`FIND_SIMILAR_OFF`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_backfill_api_v1_ai_embedding_backfill_cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_variants_api_v1_questions__question_id__variant_requests_post: {
        parameters: {
            query?: {
                /** @description Only show the cost. */
                dry_run?: boolean;
            };
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StartVariants"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VariantEstimate"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description You may not use the AI or create questions (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or request */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `VARIANTS_ALREADY_GOING`, or the model cannot be used */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The groups, format, difficulty or instruction are not allowed */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_variant_request_api_v1_variant_requests__request_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VariantRequestOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or request */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_variant_request_api_v1_variant_requests__request_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VariantRequestOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or request */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    apply_variants_api_v1_variant_requests__request_id__apply_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                request_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ApplyVariants"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AppliedVariantsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or request */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No variant ticked, or one ticked twice */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    my_usage_api_v1_ai_usage_me_get: {
        parameters: {
            query?: {
                /** @description A month, `YYYY-MM` (India time). Defaults to this month. */
                month?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UsageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    usage_api_v1_ai_usage_get: {
        parameters: {
            query?: {
                /** @description A month, `YYYY-MM` (India time). Defaults to this month. */
                month?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UsageListOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    adjust_usage_api_v1_ai_usage_adjustments_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AdjustUsage"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UsageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such member in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_quality_api_v1_ai_quality_get: {
        parameters: {
            query?: {
                /** @description First day, `YYYY-MM-DD`. */
                from?: string | null;
                /** @description Last day, `YYYY-MM-DD`. */
                to?: string | null;
                operation?: components["schemas"]["Operation"] | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QualityOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The range is backwards or longer than 180 days (`AI_QUALITY_RANGE`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    locked_parts_api_v1_ai_prompts_locked_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LockedOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_prompts_api_v1_ai_prompts_get: {
        parameters: {
            query?: {
                operation?: components["schemas"]["Operation"] | null;
                scope?: components["schemas"]["Scope"] | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplatesOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    validate_api_v1_ai_prompts_validate_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ValidateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ValidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    compare_api_v1_ai_prompts_diff_get: {
        parameters: {
            query: {
                from: string;
                to: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PromptDiffOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such version (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_template_api_v1_ai_prompts_templates__template_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_versions_api_v1_ai_prompts_templates__template_id__versions_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VersionsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_version_api_v1_ai_prompts_versions__version_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                version_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VersionOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such version (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    save_version_api_v1_ai_prompts_versions_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveVersion"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SavedVersion"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No right to change this prompt (`PERMISSION_DENIED`): the coaching's prompts need the `MANAGE_AI_PROMPTS` grant, the platform's a platform admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The instructions cannot be used (`AI_PROMPT_INVALID`, with every problem in `details.problems`), or a note, name or language is wrong */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    activate_api_v1_ai_prompts_templates__template_id__activate_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ActivateIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No right to change this prompt (`PERMISSION_DENIED`): the coaching's prompts need the `MANAGE_AI_PROMPTS` grant, the platform's a platform admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A personal prompt (`AI_PROMPT_PERSONAL_NOT_ACTIVATED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reset_api_v1_ai_prompts_templates__template_id__reset_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No right to change this prompt (`PERMISSION_DENIED`): the coaching's prompts need the `MANAGE_AI_PROMPTS` grant, the platform's a platform admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a coaching prompt (`AI_PROMPT_NOT_RESETTABLE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    adopt_default_api_v1_ai_prompts_templates__template_id__adopt_default_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No right to change this prompt (`PERMISSION_DENIED`): the coaching's prompts need the `MANAGE_AI_PROMPTS` grant, the platform's a platform admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No newer platform default (`AI_PROMPT_NO_UPDATE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    dismiss_update_api_v1_ai_prompts_templates__template_id__dismiss_update_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                template_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TemplateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No right to change this prompt (`PERMISSION_DENIED`): the coaching's prompts need the `MANAGE_AI_PROMPTS` grant, the platform's a platform admin */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such prompt (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No newer platform default (`AI_PROMPT_NO_UPDATE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_glossary_api_v1_ai_glossary_get: {
        parameters: {
            query?: {
                language?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GlossaryOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    add_term_api_v1_ai_glossary_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AddGlossaryEntry"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GlossaryEntryOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The term already has an entry (`AI_GLOSSARY_DUPLICATE`), or the language is full (`AI_GLOSSARY_FULL`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a question language, or an empty term */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    change_term_api_v1_ai_glossary__entry_id__put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                entry_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ChangeGlossaryEntry"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GlossaryEntryOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such entry (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The new term clashes (`AI_GLOSSARY_DUPLICATE`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    remove_term_api_v1_ai_glossary__entry_id__delete: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                entry_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Only the Owner and admins (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such entry (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Changed since you read it (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `If-Match` is missing (`IF_MATCH_REQUIRED`) */
            428: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    run_options_api_v1_ai_options_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOptionsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_runs_api_v1_questions__question_id__ai_runs_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    start_run_api_v1_questions__question_id__ai_runs_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StartRun"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No model or key for the operation (`AI_NO_MODEL`, `AI_KEY_MISSING`), the budget is used up (`AI_BUDGET_EXCEEDED`), or the question cannot be edited */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The question lacks what the operation needs (`AI_TAG_NEEDS_SUBJECT`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_run_api_v1_ai_runs__run_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    apply_run_api_v1_ai_runs__run_id__apply_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The run has nothing to apply or was already settled */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_run_api_v1_ai_runs__run_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not an Economy run, or already finished */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    resolve_run_api_v1_ai_runs__run_id__resolve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                run_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ResolveRun"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or run */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The run is not in `SUBMISSION_UNKNOWN` */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_check_api_v1_questions__question_id__answer_checks_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                question_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CheckRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnswerCheckOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `PERMISSION_DENIED` */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or check */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A model, key or budget cannot be used */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `AI_CHECK_NEEDS_KEY`, `AI_CHECK_NEEDS_TWO_MODELS` */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_checks_api_v1_answer_checks_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnswerChecksOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `PERMISSION_DENIED` */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or check */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    resolve_check_api_v1_answer_checks__check_id__resolve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                check_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ResolveCheck"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnswerCheckOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `PERMISSION_DENIED` */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such question or check */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `AI_CHECK_CLOSED` */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_features_api_v1_features_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeatureFlagsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_files_api_v1_ingest_files_get: {
        parameters: {
            query?: {
                /** @description Only files in this state. */
                state?: ("UPLOADED" | "RENDERING" | "READY" | "EXTRACTING" | "DONE" | "PARTIAL" | "FAILED" | "CANCELLED") | null;
                limit?: number;
                cursor?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFilePage"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    upload_file_api_v1_ingest_files_post: {
        parameters: {
            query: {
                file_name: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/octet-stream": string;
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFileOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many documents are waiting (`INGEST_TOO_MANY_IN_FLIGHT`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too large (`INGEST_FILE_TOO_LARGE`) */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not a kind of file we read (`INGEST_FILE_INVALID`) */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Too many uploads in a short time (`RATE_LIMITED`) */
            429: {
                headers: {
                    /** @description Seconds to wait before trying again */
                    "Retry-After"?: number;
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_file_api_v1_ingest_files__file_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFileOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_original_api_v1_ingest_files__file_id__original_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                    "application/octet-stream": unknown;
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_pages_api_v1_ingest_files__file_id__pages_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestPagesOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_page_image_api_v1_ingest_files__file_id__pages__page_no__image_get: {
        parameters: {
            query?: {
                size?: "full" | "thumb";
            };
            header?: never;
            path: {
                file_id: string;
                page_no: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                    "image/jpeg": unknown;
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    cancel_file_api_v1_ingest_files__file_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFileOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already finished */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    retry_file_api_v1_ingest_files__file_id__retry_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFileOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not failed or cancelled */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    purge_preview_api_v1_ingest_files__file_id__purge_preview_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PurgePreviewOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    purge_file_api_v1_ingest_files__file_id__purge_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PurgeIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestFileOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already deleted, or still being made */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    draw_api_v1_quick_tests_draw_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BuildIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DrawOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_all_api_v1_quick_tests_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TestRow"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_api_v1_quick_tests_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BuildIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TestOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    sources_api_v1_quick_tests_sources_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuestionSourceOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    pattern_questions_api_v1_quick_tests_pattern_questions_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PaperQuestionsIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PaperQuestionOut"][];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    draw_pattern_api_v1_quick_tests_pattern_draw_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PatternIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternDrawOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    swap_api_v1_quick_tests_pattern_swap_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SwapIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PatternPickOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `TEST_NO_OTHER_QUESTION`: the bank has no other one */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_pattern_api_v1_quick_tests_pattern_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SavePatternIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TestOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Refused: `ORIGIN_NOT_ALLOWED` (sent from another website), `CSRF_TOKEN_INVALID` (missing or wrong X-CSRF-Token) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_api_v1_quick_tests__test_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                test_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TestOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    word_file_api_v1_quick_tests__test_id__word_get: {
        parameters: {
            query?: {
                /** @description Add the detailed solutions at the end. */
                solutions?: boolean;
                /** @description The solutions booklet alone. */
                solutions_only?: boolean;
            };
            header?: never;
            path: {
                test_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The Word file */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": unknown;
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `WORD_UNAVAILABLE`: the Word file could not be made just now */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    print_view_api_v1_quick_tests__test_id__print_get: {
        parameters: {
            query?: {
                /** @description Add the detailed solutions at the end. */
                solutions?: boolean;
                /** @description The solutions booklet alone (M15 15d). */
                solutions_only?: boolean;
            };
            header?: never;
            path: {
                test_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The page */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/html": unknown;
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such test, or the feature is off */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description `BANK_TOO_SMALL`: `details.short` says which type and by how many */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_settings_api_v1_ingest_settings_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestSettingsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    write_settings_api_v1_ingest_settings_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SaveIngestSettings"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestSettingsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    extract_file_api_v1_ingest_files__file_id__extract_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StartedRun"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not ready, or no model chosen */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_runs_api_v1_ingest_files__file_id__runs_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IngestRunsOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_candidates_api_v1_ingest_files__file_id__candidates_get: {
        parameters: {
            query?: {
                state?: string | null;
                page_no?: number | null;
            };
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidatesOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_candidate_api_v1_ingest_candidates__candidate_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    edit_candidate_api_v1_ingest_candidates__candidate_id__content_put: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EditCandidate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already decided (`INGEST_CANDIDATE_DECIDED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date: reload and try again (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    accept_candidate_api_v1_ingest_candidates__candidate_id__accept_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already decided (`INGEST_CANDIDATE_DECIDED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date: reload and try again (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    use_key_api_v1_ingest_candidates__candidate_id__use_key_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The ETag from your last read, e.g. "rev-3". Required; a newer revision gives 412. */
                "If-Match"?: string | null;
            };
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UseKey"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already decided (`INGEST_CANDIDATE_DECIDED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date: reload and try again (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    use_keys_api_v1_ingest_files__file_id__use_keys_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UseKeysIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KeyUseOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    same_as_candidate_api_v1_ingest_candidates__candidate_id__same_as_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SameAs"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already decided (`INGEST_CANDIDATE_DECIDED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date: reload and try again (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reject_candidate_api_v1_ingest_candidates__candidate_id__reject_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RejectCandidate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Already decided (`INGEST_CANDIDATE_DECIDED`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Out of date: reload and try again (`REVISION_STALE`) */
            412: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    candidate_duplicates_api_v1_ingest_candidates__candidate_id__duplicates_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                candidate_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CandidateDuplicatesOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_sets_api_v1_ingest_golden_sets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoldenSetsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Owner and admins only (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such set or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    create_set_api_v1_ingest_golden_sets_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GoldenSetIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoldenSetOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Owner and admins only (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such set or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The name is taken (`GOLDEN_SET_EXISTS`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    add_case_api_v1_ingest_golden_sets__set_id__cases_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                set_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["GoldenCaseIn"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GoldenCaseOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Owner and admins only (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such set or candidate of yours (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not accepted, already added, or full */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_groups_api_v1_ingest_groups_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupsOut"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    place_file_api_v1_ingest_files__file_id__group_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                file_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PlaceFile"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or group of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    rename_group_api_v1_ingest_groups__group_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                group_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RenameGroup"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such document or group of yours in this coaching (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    read_storage_api_v1_storage_get: {
        parameters: {
            query?: {
                /** @description How many originals to list. */
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StorageOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Your role may not do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_all_api_v1_platform_dataset_copies_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyList"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    ask_copy_api_v1_platform_dataset_copies_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AskCopy"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    source_places_api_v1_platform_dataset_copies_places_get: {
        parameters: {
            query: {
                organization_id: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SourcePlaces"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_mine_api_v1_dataset_copies_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyList"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    approve_copy_api_v1_dataset_copies__copy_id__approve_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                copy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    accept_copy_api_v1_dataset_copies__copy_id__accept_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                copy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    decline_copy_api_v1_dataset_copies__copy_id__decline_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                copy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DatasetCopyOut"];
                };
            };
            /** @description The request is not valid (`MALFORMED_REQUEST`) */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not signed in (`UNAUTHENTICATED`) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed to do this (`PERMISSION_DENIED`) */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No such copy, or the feature is off (`NOT_FOUND`) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unexpected server error (`INTERNAL_ERROR`); quote the request_id */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
}
