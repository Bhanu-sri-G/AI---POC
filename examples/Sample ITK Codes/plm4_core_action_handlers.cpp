/*
 * @file
 *   This file contains the implementation for the core custom action handlers
 */
 /*====================================================================================================
   Date			   Description            								        Author
   ====================================================================================================
   5-May-2023      Custom action handlers code as part of BTO-50034	    Dharma Banda
   ====================================================================================================
 */
#include "plm4_core_action_handlers.h"

using namespace Teamcenter;
//using Teamcenter::Main::logger;
struct CurrentData
{
	tag_t task;
	tag_t job;
	tag_t rootTask;

	char* taskName;

	tag_t itemRev;
	char* itemRevType;
	char  itemRevId[ITEM_id_size_c + 1];
	char  itemRevName[ITEM_id_size_c + 1];

	// email notify
	char* mailSubject;
	char* mailNotifyPreference;
	char* mailRecipient;
};

extern PLM4WFHANDLERS_API int PLM4_AH_AddReviewComments(EPM_action_message_t msg)
{



	char* arg_value = NULL, * arg_value1 = NULL, * strComments = NULL, * user_id = NULL, * strDecDate = NULL;
	char** szReviewComments = NULL;
	char  szTempStr[5000] = "", szTempStr1[5000] = "";
	char* cTaskName = NULL;
	date_t decDate;
	char* szChangedStr = NULL;
	EPM_signoff_decision_t signOfDec;

	int retcode = ITK_ok, numOfReviewComments = 0, singnoffCount = 0;

	SIGNOFF_TYPE_t  memberType;

	tag_t  job = NULLTAG, task = NULLTAG, * signoffObjects = NULL, tSignOffMemberTag = NULLTAG, tUser = NULLTAG;

	TC_argument_list_t* userArgs;

	int msgAction = msg.action;


	TC_write_syslog("\n\t###PLM4_INFO: Entering -> the Action Handler: PLM4_AH_AddReviewComments\n");



	/* Input Validation */
	if (msg.task != NULLTAG)

	/* Get the root task of the job */
	if (job != NULLTAG)
	if (retcode == ITK_ok)
	{
		/* Get the arguments list */
		userArgs = msg.arguments;
	}

	TC_init_argument_list(msg.arguments);


	if (task != NULLTAG)
	{
		int	n_of_review_tasks = 0;
		int	n_of_cond_tasks = 0;
		int	n_of_ack_tasks = 0;
		int i = 0;
		tag_t tUser = NULLTAG, * tReviewTasks = NULL, tReviewTask = NULLTAG, tPerformSignoff = NULLTAG;
		tag_t* tCondTasks = NULL, tCondTask = NULLTAG;
		tag_t* tAckTasks = NULL, tAckTask = NULLTAG;
		tag_t coTarget = NULLTAG;
		int targetCount = 0;
		tag_t* targetObjects = NULL;

		if (targetCount == 0)
		{
			TC_write_syslog("\n\t###PLM4_INFO: No Target attached\n");
			return 0;
		}
		coTarget = targetObjects[0];


		/* Getting the Argument Value for argument targetobjecttype */

		if (tc_strcmp(arg_value1, "Review") == 0)
			EPM_get_type_tasks(job, eEPMReviewTask, &n_of_review_tasks, &tReviewTasks);
		else if (tc_strcmp(arg_value1, "Conditional") == 0)
			EPM_get_type_tasks(job, eEPMConditionTask, &n_of_cond_tasks, &tCondTasks);
		else if (tc_strcmp(arg_value1, "Acknowledge") == 0)
			EPM_get_type_tasks(job, eEPMAcknowledgeTask, &n_of_ack_tasks, &tAckTasks);

		// loop through all the Review Tasks and get to the Review Task indicated in the handler argument
		for (i = 0; i < n_of_review_tasks; i++)
		{
			if (tc_strcmp(cTaskName, arg_value) == 0)
			{
				tReviewTask = tPerformSignoff;
				tPerformSignoff = NULLTAG;


				break;
			}
		}
		for (i = 0; i < n_of_cond_tasks; i++)
		{
			if (tc_strcmp(cTaskName, arg_value) == 0)
			{

				tCondTask = tCondTasks[i];
				break;
			}
		}
		for (i = 0; i < n_of_ack_tasks; i++)
		{
			if (tc_strcmp(cTaskName, arg_value) == 0)
			{
				tAckTask = tAckTasks[i];
				break;
			}
		}

		tag_t			tLoginGroupMember = NULLTAG;
		tag_t			tCurrentGroupMember = NULLTAG;
		tag_t			tLoginUser = NULLTAG;



		tag_t			tSignOffMemberUser = NULLTAG;


		if (tReviewTask != NULLTAG)
		{
			char* personName = NULL;
			tag_t tSignOffGroupMember = NULLTAG;
			if (singnoffCount > 0 && signoffObjects != NULL)
			{
				if (singnoffCount > 1)
				{
					for (int inx = 0; inx < singnoffCount; inx++)
					{

						if (signOfDec != EPM_no_decision)
						{

							if (memberType == SIGNOFF_RESOURCEPOOL)
							{


							}
							else if (memberType == SIGNOFF_GROUPMEMBER)
							{
							}
							if (tSignOffGroupMember == tCurrentGroupMember)
							{
								tc_strcat(szTempStr1, strDecDate);


								tc_strcat(szTempStr1, "|");

								tc_strcat(szTempStr1, personName);

								tc_strcat(szTempStr1, "|");

								tc_strcat(szTempStr1, cTaskName);
								tc_strcat(szTempStr1, "|");


								if (signOfDec == EPM_approve_decision)
								{
									tc_strcat(szTempStr1, "Approved");
								}
								else
								{
									tc_strcat(szTempStr1, "Rejected");
								}

								tc_strcat(szTempStr1, "|");
								PLM4_replace_chars(strComments, '\n', ' ');
								STRNG_replace_str(strComments, "\"", "&quot;", &szChangedStr);

								tc_strcat(szTempStr1, szChangedStr);
							}


						}
					}
				}
				else if (singnoffCount == 1)
				{
					if (signOfDec != EPM_no_decision)
					{

						if (memberType == SIGNOFF_RESOURCEPOOL)
						{
							//EPM_get_resource_pool_name(memberType, &resourcepool_name);

						}
						else
						{
						}

						tc_strcat(szTempStr1, strDecDate);


						tc_strcat(szTempStr1, "|");

						tc_strcat(szTempStr1, personName);

						tc_strcat(szTempStr1, "|");

						tc_strcat(szTempStr1, cTaskName);
						tc_strcat(szTempStr1, "|");


						if (signOfDec == EPM_approve_decision)
						{
							tc_strcat(szTempStr1, "Approved");
						}
						else
						{
							tc_strcat(szTempStr1, "Rejected");
						}

						tc_strcat(szTempStr1, "|");
						PLM4_replace_chars(strComments, '\n', ' ');
						STRNG_replace_str(strComments, "\"", "&quot;", &szChangedStr);

						tc_strcat(szTempStr1, szChangedStr);


					}
				}



			}
		}
		else if (tAckTask != NULLTAG)
		{
			char* personName = NULL;
			if (singnoffCount > 0 && signoffObjects != NULL)
			{
				for (int iny = 0; iny < singnoffCount; iny++)
				{
					if (signOfDec != EPM_no_decision)
					{
						if (memberType == SIGNOFF_GROUPMEMBER)
						{

							tc_strcat(szTempStr1, strDecDate);
							tc_strcat(szTempStr1, "|");
							tc_strcat(szTempStr1, personName);
							tc_strcat(szTempStr1, "|");
							tc_strcat(szTempStr1, cTaskName);
							tc_strcat(szTempStr1, "|");

							if (signOfDec == EPM_approve_decision)
							{
								tc_strcat(szTempStr1, "Approved");
							}
							else
							{
								tc_strcat(szTempStr1, "Rejected");
							}

							tc_strcat(szTempStr1, "|");
							PLM4_replace_chars(strComments, '\n', ' ');
							STRNG_replace_str(strComments, "\"", "&quot;", &szChangedStr);

							tc_strcat(szTempStr1, szChangedStr);

						}
					}
				}
			}
		}
		else if (tCondTask != NULLTAG)
		{
			scoped_smptr< char > reviewComments;
			scoped_smptr< char > respParty;
			scoped_smptr< char > taskResult;
			scoped_smptr< char > taskName;
			date_t lastModDate;
			char* strLastModDate = NULL;
			char* szChangedStr1 = NULL;



			tc_strcat(szTempStr1, strLastModDate);


			tc_strcat(szTempStr1, "|");

			tc_strcat(szTempStr1, respParty.getString());

			tc_strcat(szTempStr1, "|");

			tc_strcat(szTempStr1, taskName.getString());
			tc_strcat(szTempStr1, "|");

			tc_strcat(szTempStr1, taskResult.getString());

			tc_strcat(szTempStr1, "|");

			PLM4_replace_chars((char*)reviewComments.getString(), '\n', ' ');
			STRNG_replace_str((char*)reviewComments.getString(), "\"", "&quot;", &szChangedStr1);
			tc_strcat(szTempStr1, szChangedStr1);



		}
		else if (tc_strcmp(arg_value1, "Abort") == 0)
		{
			scoped_smptr< char > reviewComments;
			scoped_smptr< char > respParty;
			scoped_smptr< char > taskResult;
			scoped_smptr< char > taskName;
			date_t lastModDate;
			char* strLastModDate = NULL;
			char* szChangedStr1 = NULL;



			tc_strcat(szTempStr1, strLastModDate);


			tc_strcat(szTempStr1, "|");

			tc_strcat(szTempStr1, respParty.getString());

			tc_strcat(szTempStr1, "|");

			tc_strcat(szTempStr1, taskName.getString());
			tc_strcat(szTempStr1, "|");

		//tc_strcat(szTempStr1, taskResult.getString());
		tc_strcat(szTempStr1, "Aborted");
		tc_strcat(szTempStr1, "|");
		POM_AM__set_application_bypass(TRUE);
		PLM4_replace_chars((char*)reviewComments.getString(), '\n', ' ');
		STRNG_replace_str((char*)reviewComments.getString(), "\"", "&quot;", &szChangedStr1);
		tc_strcat(szTempStr1, szChangedStr1);
		POM_AM__set_application_bypass(FALSE);

		}
		else
			TC_write_syslog("\n\t###PLM4_INFO: the Action Handler: PLM4_AH_addReviewComments: Could not find required tReviewTask or Conditional task\n");

		if (szTempStr1 != NULL && tc_strlen(szTempStr1) > 0)
		{
			logical loaded = false;
			char** pszInitComments = (char**)MEM_alloc(sizeof(char*) * (1));

			if (numOfReviewComments > 0 && szReviewComments != NULL)
			{
				if (!loaded)
				{
					POM_AM__set_application_bypass(TRUE);
					/*if (signOfDec == EPM_reject_decision)
					{
					}*/
					POM_AM__set_application_bypass(FALSE);
				}
				else
				{
					POM_AM__set_application_bypass(TRUE);

					/*if (signOfDec == EPM_reject_decision)
					{
					}*/
					POM_AM__set_application_bypass(FALSE);
				}


			}
			else
			{
				//pszInitComments[0] = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(szTempStr) + 1));
				//tc_strcpy(pszInitComments[0], szTempStr1);
				pszInitComments[0] = MEM_string_copy(szTempStr1);
				if (!loaded)
				{
					POM_AM__set_application_bypass(TRUE);
					/*if (signOfDec == EPM_reject_decision)
					{
					}*/
					POM_AM__set_application_bypass(FALSE);
				}
				else
				{
					POM_AM__set_application_bypass(TRUE);

					/*if (signOfDec == EPM_reject_decision)
					{
					}*/
					POM_AM__set_application_bypass(FALSE);

				}

			}
			if (pszInitComments)
			{
				MEM_free(pszInitComments);
			}

		}


		/* free memory */
		if (targetObjects != NULL) {
			MEM_free(targetObjects);
			targetObjects = NULL;
		}

	}//if(task != NULLTAG)


	TC_write_syslog("\n\t###PLM4_INFO: Leaving-> the Action Handler: PLM4_AH_AddReviewComments\n");
	return retcode;


}

extern PLM4WFHANDLERS_API int  PLM4_AH_AssignValidationApprovers(EPM_action_message_t msg)
{
	TC_write_syslog("*** Entering into PLM4_AH_AssignValidationApprovers action handler *** \n");

	int iFail = ITK_ok;
	char* attachment = NULL;

	tag_t tRootTask = NULLTAG;
	int nTargets = 0;
	tag_t* targets = NULL;
	char* locPropTC = NULL;
	char* tmpLocPropTC = NULL;
	char* tmpRString = NULL;
	logical loaded = false;
	char* validGrp1 = NULL;

	try
	{
		/* Getting the target object */


		if (iFail != ITK_ok)
		{
			TC_write_syslog("*** Error getting workflow target Error code %d \n", iFail);
			TC_write_syslog("*** Leaving from PLM4_AH_AssignValidationApprovers action handler ***  \n");
			return iFail;
		}




		if (locPropTC != NULL && tc_strlen(locPropTC) > 0)
		{
			int validGrpLen = 200;
			int locLen = tc_strlen(locPropTC);
			char* validGrp = NULL;

			validGrp = (char*)MEM_alloc(sizeof(char) * (validGrpLen + 1));
			tc_strcpy(validGrp, ".Validation Engineering::Validation Manager");

			tmpRString = (char*)MEM_alloc(sizeof(char) * (validGrpLen + locLen + 1));
			tc_strcat(tmpRString, locPropTC);
			tc_strcat(tmpRString, validGrp);
			printf("value of location Group %s\n", tmpRString);

			if (!loaded)
			{
			}
			else
			{
			}
		}
		else
		{

			int validGrpLen = 200;
			//int locLen = tc_strlen(locPropTC);
			char* validGrp = NULL;

			validGrp1 = (char*)MEM_alloc(sizeof(char) * (validGrpLen + 1));
			tc_strcpy(validGrp1, "Validation Engineering");
			tc_strcat(validGrp1, "::Validation Manager");


			printf("value of location Group %s\n", validGrp1);



			if (!loaded)
			{
			}
			else
			{
			}
		}

	}
	catch (...)
	{
		TC_write_syslog("PLM4_AH_AssignValidationApprovers : Exception \n");
		//return EPM_nogo;
	}

	TC_write_syslog("*** Exiting from PLM4_AH_AssignValidationApprovers action handler ***  \n");
	return iFail;
}

extern PLM4WFHANDLERS_API int  PLM4_AH_SetLocationChange(EPM_action_message_t msg)
{
	TC_write_syslog("*** Entering into PLM4_AH_SetLocationChange action handler *** \n");
	int iFail = ITK_ok;

	tag_t tRootTask = NULLTAG;


	int nTargets = 0;
	tag_t* targets = NULL;
	char* locPropTC = NULL;
	char* tmpLocPropTC = NULL;

	try
	{
		/* Getting the target object */

		if (iFail != ITK_ok)
		{
			TC_write_syslog("*** Error getting workflow target Error code %d \n", iFail);
			TC_write_syslog("*** Leaving from PLM4_AH_SetLocationChange action handler ***  \n");
			return iFail;
		}



		logical loaded = false;

		if (locPropTC == NULL && tmpLocPropTC == NULL)
		{

			if (!loaded)
			{

			}
			else
			{

			}
		}
		else if (locPropTC != NULL && tmpLocPropTC != NULL && tc_strcmp(locPropTC, tmpLocPropTC) == 0)
		{
			if (!loaded)
			{

			}
			else
			{

			}

		}
		else if ((locPropTC != NULL && tmpLocPropTC != NULL && tc_strcmp(locPropTC, tmpLocPropTC) != 0) ||
			(locPropTC == NULL && tmpLocPropTC != NULL))
		{

			if (!loaded)
			{


			}
			else
			{


			}
		}

	}
	catch (...)
	{
		TC_write_syslog("PLM4_AH_SetLocationChange: Exception \n");
	}

	TC_write_syslog("*** Leaving from PLM4_AH_SetLocationChange action handler ***  \n");
	return iFail;
}

struct __mail_attributes_s
{
	char* subject;
	char* notifypref;
	//report_e report_type;
	logical url;
	logical rich_url;
	logical dhtml_url;

};
extern PLM4WFHANDLERS_API int  PLM4_AH_SendVREmail(EPM_action_message_t msg)
{
	TC_write_syslog("*** Entering into PLM4_AH_SendVREmail action handler *** \n");

	int iFail = ITK_ok;
	tag_t tRootTask = NULLTAG;
	tag_t  job = NULLTAG;
	tag_t rootJob = NULLTAG;

	char file_name[100];
	char subject[BUFSIZ + 1];
	int surrCount = 0;
	scoped_smptr<tag_t> surrTags;
	struct __mail_attributes_s attrs;
	counted_tag_list_t recipients;         /* call MEM_free */
	counted_tag_list_t respoolList;         /* call MEM_free */

	counted_list_t     mail_addresses;     /* call MEM_free */
	counted_list_t     final_mail_list;    /* call MEM_free */
	counted_list_t     mail_cc_addresses;

	/* initialize mail attributes here...*/
	attrs.subject = 0;
	attrs.notifypref = 0;

	attrs.url = 0;
	attrs.rich_url = 0;
	attrs.dhtml_url = 0;


	/* start of initialization tasks */

	subject[0] = '\0';
	recipients.count = 0;
	respoolList.count = 0;
	mail_addresses.count = 0;
	mail_cc_addresses.count = 0;

	final_mail_list.count = 0;
	final_mail_list.list = 0;
	mail_cc_addresses.list = 0;
	/* Initialize global variables for AliasList */
	//address_list = NULL;

	recipients.list = (tag_t*)MEM_alloc(INIT_LIST_SIZE * (sizeof(tag_t)));
	respoolList.list = (tag_t*)MEM_alloc(INIT_LIST_SIZE * (sizeof(tag_t)));
	mail_addresses.list = (char**)MEM_alloc(INIT_LIST_SIZE * sizeof(char*));


	if ((recipients.list == NULL) || (mail_addresses.list == NULL) || (respoolList.list == NULL))
	{
		iFail = SS_NOMEM;
	}

	try
	{


		/* Getting the target object */
		/* Input Validation */
		if (msg.task != NULLTAG)
		{
		}

		int nTargets = 0;
		tag_t* targets = NULL;



		//Get handler arguments
		iFail = get_notify_arguments(msg, &recipients, &mail_addresses, &attrs, &respoolList);


		EPM_get_current_surrogates(recipients.count, recipients.list, &surrCount, &surrTags);
		for (int i = 0; i < surrCount; ++i)
		{
			EPM__add_to_tag_list(surrTags[i], &recipients);
		}

		/* remove deuplicate users */
		EPM_remove_duplicate_tags(&(recipients.count), &(recipients.list));


		/* get list of mail address */
		EPM_get_mailing_list(recipients.count, recipients.list, &mail_addresses);

		char* objectType = NULL;
		if (objectType != NULL && tc_strcmp(objectType, "PLM4_Valid_RptRevision") == 0)
		{
			int nCC = 0;
			char** ccEmails = NULL;
			AOM_ask_value_strings(targets[0], "plm4_distribution_list", &nCC, &ccEmails);
			if (nCC > 0 && ccEmails != NULL)
			{
				char** new_list = (char**)MEM_realloc(mail_addresses.list, (mail_addresses.count + nCC) * sizeof(char*));

				for (int icc = 0; icc < nCC; icc++)
				{
					new_list[mail_addresses.count + icc] = ccEmails[icc];

				}
				mail_addresses.list = new_list;
				mail_addresses.count += nCC;
			}
			/*for (int i = 0; i < mail_addresses.count; i++) {
				printf("  %s\n", mail_addresses.list[i]);
			}*/

		}

		/* remove duplicate mailing addresses */
		EPM_remove_duplicate_strings(mail_addresses.count, mail_addresses.list, &(final_mail_list.count), &(final_mail_list.list));

		// Get cc emails if the target is  Validatin Request Revision

		if (objectType != NULL && tc_strcmp(objectType, "PLM4_Valid_ReqRevision") == 0)
		{
			int nCC = 0;
			char** ccEmails = NULL;
			AOM_ask_value_strings(targets[0], "plm4_add_cc_recipients", &nCC, &ccEmails);
			if (nCC > 0 && ccEmails != NULL)
			{
				mail_cc_addresses.count = nCC;
				mail_cc_addresses.list = (char**)MEM_alloc(nCC * sizeof(char*));
				for (int icc = 0; icc < nCC; icc++)
				{
					mail_cc_addresses.list[icc] = ccEmails[icc];
				}
			}

		}
		if (objectType != NULL)
			MEM_free(objectType);

		// build mail body file
		iFail = write_mail_body(attrs.notifypref, targets[0], file_name);

		//build  mail subject
		char* objString = NULL;
		iFail = WSOM_ask_id_string(targets[0], &objString);
		HANDLE_ERROR("WSOM_ask_id_string", iFail);
		sprintf(subject, "%s-%s", objString, attrs.subject);

		//send email
		iFail = mailSendOSmail(subject, final_mail_list, mail_cc_addresses, file_name);


		SAFE_SM_FREE(recipients.list);
		SAFE_SM_FREE(respoolList.list);
		release_string_array(mail_addresses.count, mail_addresses.list);
		release_string_array(final_mail_list.count, final_mail_list.list);
		release_string_array(mail_cc_addresses.count, mail_cc_addresses.list);

		if (file_name != NULL)
			unlink(file_name);

		if (iFail != ITK_ok)
		{
			return iFail;
		}


	}
	catch (...)
	{
		TC_write_syslog("PLM4_AH_SendVREmail: Exception \n");

	}
CLEAN_EXIT:
	return iFail;
	TC_write_syslog("*** Exiting from PLM4_AH_SendVREmail action handler ***  \n");

}


extern PLM4WFHANDLERS_API int  PLM4_AH_RemoveSignoffProfile(EPM_action_message_t msg)
{
	TC_write_syslog("*** Entering into PLM4_AH_RemoveSignoffProfile action handler *** \n");
	int iFail = ITK_ok;
	int nArgumentCount = 0;
	char* cpWorkflowArgument = NULL;
	char* spArgName = NULL;
	char* spArgValue = NULL;
	char* szTaskName = NULL;
	char* attachment = NULL;
	tag_t tRootTask = NULLTAG;
	tag_t* Objs = NULL;
	tag_t  job = NULLTAG;
	tag_t rootJob = NULLTAG;
	int attachment_types[1] = { EPM_signoff_attachment };
	int n_of_review_tasks = 0;
	tag_t* tReviewTasks = NULL;
	char* cTaskName = NULL;
	int n_sign_offs = 0;
	EPM_task_type_t 	EPMReviewTask;
	tag_t			tReviewTask = NULLTAG;
	tag_t           tSelectSignoff = NULLTAG;
	tag_t* tSignoffs = NULL;
	try
	{


		/* Getting the target object */
		/* Input Validation */
		if (msg.task != NULLTAG)
		{
		}

		int nTargets = 0;
		tag_t* targets = NULL;
		if (iFail != ITK_ok)
		{
			return iFail;
		}
		logical valueLog = false;
		char* locPropTC = NULL;
		char* validGrp1 = NULL;
		tag_t	tNewProfileSignOff = NULLTAG;


		logical loaded = false;

		if (valueLog)
		{

			validGrp1 = (char*)MEM_alloc(sizeof(char) * (100));
			if (locPropTC != NULL && tc_strlen(locPropTC) > 0)
			{
				tc_strcpy(validGrp1, locPropTC);
				tc_strcat(validGrp1, ".Validation Engineering");
			}
			else
			{
				tc_strcpy(validGrp1, "Validation Engineering");
			}
			/* Get arguments count */
			nArgumentCount = TC_number_of_arguments(msg.arguments);

			/* Loop through the handler arguments */
			for (int argCount = 0; argCount < nArgumentCount; argCount++)
			{
				cpWorkflowArgument = TC_next_argument(msg.arguments);


				/* Check the arguments of hanlder and copy the values to variables */
				if (tc_strcasecmp(spArgName, "task_name") == 0)
				{
					szTaskName = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
					tc_strcpy(szTaskName, spArgValue);
				}

			}





				// loop through all the Review Tasks and get to the Review Task mentioned in the handler argument
				for (int i = 0; i < n_of_review_tasks; i++)
				{
					if (tc_strcmp(cTaskName, szTaskName) == 0)
					{

						remove_signoff_profile(tReviewTasks[i]);
						try
						{
							tag_t tRootTask = NULLTAG;

							tag_t tTask = msg.task;


							if (msg.action == EPM_start_action && msg.proposed_state == EPM_started)
							{
								tag_t tGroup = NULLTAG;


								tag_t tRole = NULLTAG;

								tag_t tPool = NULLTAG;
								char type_name[] = "ProposedResponsibleParty";
								tag_t type;

								tag_t participant = NULLTAG;
								int n = 0;
								//scoped_smptr<tag_t> tSignoffs;
								tag_t* tSignoffs = NULL;


							}
						}
						catch (IFail& ex)
						{
							return ex.ifail();
						}
					}//if(tc_strcmp(cTaskName, cArgValue)==0)
					SAFE_SM_FREE(szTaskName);

				}//for(i=0;i<n_of_review_tasks;i++)

			if (!loaded)
			{


			}
			else
			{


			}

		}

	}
	catch (...)
	{
		TC_write_syslog("PLM4_AH_RemoveSignoffProfile: Exception \n");

	}

	TC_write_syslog("*** Exiting from PLM4_AH_RemoveSignoffProfile action handler ***  \n");
	return iFail;
}


int remove_signoff_profile(tag_t review_task)
{
	int ifail = ITK_ok;
	ResultStatus rstat;
	try
	{
		int n_tasks = 0;
		scoped_smptr<tag_t> tasks;
		rstat = AOM_ask_value_tags(review_task, "child_tasks", &n_tasks, &tasks);
		for (int ii = 0; ii < n_tasks; ii++)
		{
			scoped_smptr<char> task_type;
			rstat = AOM_UIF_ask_value(tasks[ii], "object_type", &task_type);
			if (strcmp(task_type.getString(), "Select Signoff Team Task") == 0)
			{
				tag_t sst_task = tasks[ii];

				EPM_state_t state;
				rstat = EPM_ask_state(sst_task, &state);
				if (state == EPM_completed)
				{
					ifail = EPM_already_completed;
					cout << "Cannot remove signoff profile because the";
					cout << " select-signoff-team task is complete." << endl;
				}
				else
				{
					int n_signoff = 0;
					scoped_smptr<tag_t> signoffs;
					rstat = EPM_ask_attachments(sst_task, EPM_signoff_attachment,
						&n_signoff, &signoffs);
					if (n_signoff == 0)
					{
						cout << "No signoff profiles exist!" << endl;
					}
					else
					{
						tag_t member = NULLTAG;
						SIGNOFF_TYPE_t type;
						rstat = EPM_ask_signoff_member(signoffs[0], &member, &type);

						tag_t groupmembers[1] = { member };
						rstat = EPM_remove_signoffs(review_task, 1, &groupmembers[0]);

					}
				}
			}
		}
	}
	catch (const IFail& e)
	{
		ifail = e.ifail();
		/*
			EPM_signoff_profile_not_staffed is returned like an error
			but is really only information.
		*/
		if (ifail == EPM_signoff_profile_not_staffed)
		{
			cout << "INFORMATION: The required staffing for the signoff";
			cout << " profiles are not complete." << endl;
		}
		else
		{
			char* err_str = NULL;
			cout << "error " << e.ifail() << endl;
			printf("%s\n", e.getMessage().c_str());
			cout << e.getMessage() << endl;;
			//Teamcenter::CoreModelGeneral::tccore::logger()->error(e.ifail(), e.getMessage().c_str());
			//logger()->error(e.ifail(), e.getMessage().c_str());
			TC_Get_ErrorText(ifail, &err_str);
			TC_write_syslog("+++++ ERROR TEXT: %s\n", err_str);
			TC_write_syslog("+++++ ERROR NUMBER: %d\n", ifail);
			fprintf(stderr, "+++++ ERROR: %d %s\n\n", ifail, err_str);
			TC_write_syslog("\n\n+++++ ERROR: %d %s\n\n", ifail, err_str);
			if (err_str) MEM_free(err_str);

		}
	}
	return ifail;
}






// this routine will send email message with data define in preference

static char** address_list;

static int TC_Print_Error(
	const int ifail   /* <I> */,
	char** itkerr_str /*<OF>*/
)
{

	char* err_str = NULL;

	TC_Get_ErrorText(ifail, &err_str);
	TC_write_syslog("+++++ ERROR TEXT: %s\n", err_str);
	TC_write_syslog("+++++ ERROR NUMBER: %d\n", ifail);
	fprintf(stderr, "+++++ ERROR: %d %s\n\n", ifail, err_str);
	TC_write_syslog("\n\n+++++ ERROR: %d %s\n\n", ifail, err_str);
	*itkerr_str = (char*)MEM_alloc(((int)tc_strlen(err_str) + 1) * sizeof(char));
	*itkerr_str = tc_strcpy(*itkerr_str, err_str);
	if (err_str) MEM_free(err_str);
	return ifail;

}
static int TC_Get_ErrorText(
	const int iErrorNumber    /* <I> */,
	char** ppszErrorStackText /*<OF>*/
)
{
	int          iRetCode = ITK_ok;
	int          iErrorCount = 0;
	const int* piSeverities = NULL;
	const int* piErrorCodes = NULL;
	const char** pszErrorText = NULL;
	logical      bErrorFound = false;
	int iIterator = 0;

	iRetCode = EMH_ask_errors(&iErrorCount, &piSeverities, &piErrorCodes, &pszErrorText);
	if (iRetCode != ITK_ok)
	{
		TC_write_syslog("+++++ ERROR: error occured during the EMH_ask_errors fuction call\n");
	}
	for (iIterator = (iErrorCount - 1); ((iIterator > -1) && (bErrorFound == false)); iIterator--)
	{
		if (piErrorCodes[iIterator] == iErrorNumber)
		{
			//Error Found
			bErrorFound = true;
			(*ppszErrorStackText) = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(pszErrorText[iIterator]) + 1));

			tc_strcpy((*ppszErrorStackText), pszErrorText[iIterator]);
		}

	}
	return iRetCode;
}
int parseData(char* linedata, char* delimiter, char*** data)
{
	int i = 0;
	char** strings = NULL;

	char* str = NULL;

	do
	{
		strings = (char**)realloc(strings, sizeof(char*) * (i + 1));
		strings[i] = NULL;

		str = strstr(linedata, delimiter);

		if (NULL == str)   //String doesn't contain the delimiter
		{
			strings[i] = (char*)malloc(sizeof(char) * (strlen(linedata) + 1));
			strcpy(strings[i], linedata);
		}
		else if (strlen(str) == strlen(linedata))  //String starts with the delimiter
		{
			if (strlen(str) == 1)  //String str contains only one last delimiter, means the string linedata ends with a delimiter. e.g. "AAA$BB$"
			{
				str = NULL;
			}
			else
			{
				strings[i] = (char*)malloc(sizeof(char) * (1));
				strcpy(strings[i], "");
				linedata = linedata + strlen(delimiter);
			}
		}
		else
		{
			strings[i] = (char*)malloc(sizeof(char) * (str - linedata + 1));
			strncpy(strings[i], linedata, str - linedata);
			strings[i][str - linedata] = '\0';
			linedata = str + strlen(delimiter);
		}
		++i;
	} while (NULL != str);

	// These lines are for inserting a NULL string at the end so that the calling function can check for it.
	strings = (char**)realloc(strings, sizeof(char*) * (i + 1));
	strings[i] = NULL;

	*data = strings;

	return i;
}
char* replace_char_in_string(char* string, char to_search, char to_replace_with)
{
	char* buf;
	int i = 0, j = 0;
	char temp[1024];

	while (string[i] != '\0')
	{
		if (string[i] == to_search)
		{
			temp[j] = to_replace_with;
			i++;
			j++;
		}
		else
			temp[j++] = string[i++];
	}
	temp[j] = '\0';
	buf = (char*)malloc(strlen(temp) + 1);
	tc_strcpy(buf, temp);
	// printf("%s\n",buf);
	return buf;
}
// get users email address

char* getEmailAddress(tag_t user_tag)
{
	char* email_address = NULL;
	tag_t person_tag = NULLTAG;
	int PLM_RETURN = ITK_ok;
	char* userName = NULL;

	PLM_RETURN = SA_ask_user_person(user_tag, &person_tag);
	HANDLE_ERROR("SA_ask_user_person", PLM_RETURN);
	FAILURE_CLEANUP(PLM_RETURN);
	if (PLM_RETURN == ITK_ok)
	{
		PLM_RETURN = SA_ask_person_email_address(person_tag, &email_address);
		HANDLE_ERROR("SA_ask_person_email_address", PLM_RETURN);
		FAILURE_CLEANUP(PLM_RETURN);

		PLM_RETURN = SA_ask_person_name2(person_tag, &userName);
		HANDLE_ERROR("SA_ask_person_name2", PLM_RETURN);
		FAILURE_CLEANUP(PLM_RETURN);


		if (strlen(email_address) < 5 || PLM_RETURN != ITK_ok)
		{

			PLM4_DEBUG(TC_write_syslog("This user has invalid email address [%s] [%s]\n", userName, email_address));
			email_address = NULL;
		}
	}
CLEAN_EXIT:

	SAFE_FREE(userName);
	return email_address;
}  // end char* g
void clearStringArray(char** values, int n_entries)
{
	int ii = 0;

	if (n_entries > 0)
	{
		for (ii = 0; ii < n_entries; ii++)
		{

			SAFE_FREE(values[ii]);
		}

		SAFE_FREE(values);
	}
}
/*void replaceStr(char str[], int strLen, char ch)
{
	int index;
	for (index = 0; index < strLen; ++index)
	{
		// Replace special characters with given character
		switch (str[index])
		{
		case ' ':
		case '~':
		case '!':
		case '@':
		case '#':
		case '$':
		case '%':
		case '^':
		case '&':
		case '(':
		case ')':
		case '+':
		case '{':
		case '}':
		case '?':
		case '=':
		case '[':
		case ']':
		case ';':
		case '\'':
		case ':':
		case ',':
		case '/':	// added 5/10/07
		case '`':   // added from here down for expanding on other special character 5/15/07
		case '*':
		case '|':
		case '"':
		case '\\':
		case '<':
		case '>':
			// Found speical character thus replace it
			*(str + index) = ch;
			break;
		} // end switch

	} // end for
}// end method
*/
void clearParseArray(char** inputColumns, int iCount)
{
	int j = 0;
	if (iCount == 0)
		return;
	for (j = 0; j < iCount; j++)
		free(inputColumns[j]);

	free(inputColumns);
}
static int my_free(char* var)
{
	if (var != NULL)
	{
		free(var);
		var = NULL;
	}
	return 1;
}

static int get_notify_arguments(EPM_action_message_t msg, counted_tag_list_t* recipients, counted_list_t* mail_addresses, struct __mail_attributes_s* attrs, counted_tag_list_t* respools)

/*
 *  description: this function will parse the arguments passed to the
 *               handler and return the recipients in an array of strings,
 *               the user-specified subject in a string and the user
 *               specified content in a string.
 */
{
	int rcode = ITK_ok;
	int arg_cnt;
	int cntr;
	char* arg = NULL;
	char* flag = NULL;         /* MEM_free this */
	char* value = NULL;        /* MEM_free this */
	char* normal_value = NULL; /* MEM_free this */
	const char* SEP_DEFAULT = ",";
	char* sep = NULL;
	int pref_count = 0;

	/* store the $RESOURCE_POOL_ARG and process it as last argument*/
	//char szResourcePoolArg[ MAX_RES_POOL_ARG_SIZE ];
	logical res_pool_found = false;
	char szResourcePoolArg[60];
	szResourcePoolArg[0] = 0;
	TC_init_argument_list(msg.arguments);
	arg_cnt = TC_number_of_arguments(msg.arguments);

	if (arg_cnt <= 0)
	{
		rcode = EPM_missing_req_arg;
	}

	if (rcode == ITK_ok)
	{
		rcode = EPM_setup_parser(msg.task);
	}

	rcode = PREF_initialize();
	if (rcode == ITK_ok)
	{
		rcode = PREF_ask_value_count("EPM_ARG_target_user_group_list_separator", &pref_count);
	}
	if ((rcode == ITK_ok) && pref_count != 0)
	{
		rcode = PREF_ask_char_value("EPM_ARG_target_user_group_list_separator", 0, &sep);
	}
	if (ITK_ok == rcode && (0 == sep || (0 != sep && strlen(sep) < 1)))
	{
		sep = (char*)MEM_alloc(strlen(SEP_DEFAULT) + 1);
		strcpy(sep, SEP_DEFAULT);
	}

	/* loop through the arguments and extract the options */
	for (cntr = 1; cntr <= arg_cnt && rcode == ITK_ok; cntr++)
	{
		arg = TC_next_argument(msg.arguments);


		rcode = ITK_ask_argument_named_value((const char*)arg, &flag, &value);
		if (rcode == ITK_ok)
		{
			if (value != NULL)
			{
				rcode = EPM_substitute_keyword(value, &normal_value);
			}
			else
			{
				TC_write_syslog("File %s; Line # %d; given null value for %s", __FILE__, __LINE__, flag);
				value = (char*)MEM_alloc(strlen(ERROR_MSG) + 1);
				strcpy(value, ERROR_MSG);
			}
		}
		if (rcode == ITK_ok)
		{
			if (strcmp("recipient", flag) == 0)
			{
				/* recipient switch detected */
				char* data_type = NULL;
				char* add_value = NULL;
				char** receipt_values = NULL;
				int receipt_count = 0;
				int ii = 0;
				EPM__parse_string(value, sep, &receipt_count, &receipt_values);

				for (ii = 0; ii < receipt_count; ii++)
				{
					rcode = EPM__ask_data_type_and_value(receipt_values[ii], &data_type, &add_value);

					/* if value is $RESOURCE_POOL_ARG then store it, this will be processed as last argument.*/
					if ((res_pool_found == false) && (res_pool_found = isResourcePoolArg(receipt_values[ii])) == true)
					{
						strcpy(szResourcePoolArg, receipt_values[ii]);

						/* EPM__ask_data_type_and_value() returns error code "33020" EPM_invalid_argument.
						 * this error is not stored on ERROR stack, just ignore the error
						 */
						if (rcode == EPM_invalid_argument)
						{
							rcode = ITK_ok;
						}

						continue;
					}

					if ((tc_strcasecmp(data_type, ALIST_CLASS_NAME) == 0) ||
						(tc_strcasecmp(data_type, ADDRESSLIST_CLASS_NAME) == 0)
						)
					{
						/* Process AliasList and store individual user names */
						tag_t alist = NULLTAG;

						rcode = MAIL_find_alias_list2((const char*)add_value, &alist);
						if (rcode == ITK_ok)
						{
							if (alist != null_tag)
							{
								rcode = process_aliaslist_recipient(alist, mail_addresses);
							}
							else
							{
								rcode = WSOUIF_object_not_found;
							}
						}
					}
					else
					{
						/*<jiho> April 16, 2001 pass original value to ask_os_address()*/
						/* call to ask_os_address will convert any Token to the users mail addresses
						 * but it will not convert Resource Pool assignments, that�s taken care in another
						 * call later on
						 */

						rcode = ask_os_address((const char*)receipt_values[ii], msg.task, recipients, mail_addresses, respools);
						// if dynamic participant keyword cannot be resolved to a user/groupmember or resource pool, write message to syslog
						if (recipients->count == 0 && respools->count == 0 && mail_addresses->count == 0)
						{
							//char task_name[WSO_name_size_c + 1];
							char* task_name = NULL;
							rcode = EPM_ask_name2(msg.task, &task_name);
							if (rcode == ITK_ok)
							{
								TC_write_syslog("Task '%s' dynamic participant keyword '%s' specified on handler 'CR-notify' cannot be resolved to a user/groupmember or resource pool.\n", task_name, (const char*)receipt_values[ii]);
							}
						}
					}
					SAFE_SM_FREE(data_type);
					SAFE_SM_FREE(add_value);
				}
				for (ii = 0; ii < receipt_count; ii++)
				{
					SAFE_SM_FREE(receipt_values[ii]);
				}
				SAFE_SM_FREE(receipt_values);
			}
			else if (strcmp("subject", flag) == 0)
			{
				/* subject switch detected */
				if (normal_value != NULL)
				{
					attrs->subject = (char*)MEM_alloc(strlen(normal_value) + 1);
					if (attrs->subject != NULL)
					{
						strcpy(attrs->subject, normal_value);
					}
					else
					{
						rcode = SS_NOMEM;
					}
				}
			}
			else if (strcmp("notifypref", flag) == 0)
			{
				/* comments switch detected */
				if (normal_value != NULL)
				{
					attrs->notifypref = (char*)MEM_alloc(strlen(normal_value)
						+ 2);
					if (attrs->notifypref != NULL)
					{
						strcpy(attrs->notifypref, normal_value);
					}
					else
					{
						rcode = SS_NOMEM;
					}
				}
			}
			else
			{
				//TC_write_syslog("File: %s; Line # %d; CR_notify -- given bad argument %s\n", __FILE__, __LINE__, flag);
				//rcode = EPM_invalid_argument;
			}
		}

		SAFE_SM_FREE(flag);
		SAFE_SM_FREE(value);
		SAFE_SM_FREE(normal_value);

	}/* end of for loop */

	/* handle -recipient=resourcepool:groupname::rolename here */
	if ((rcode == ITK_ok) && (respools->count > 0))
	{
		/* check to see if any $RESOURCE_POOL_ARG was supplied as recipient*/
		if (szResourcePoolArg[0] != 0)
		{
			rcode = add_resourcepool_arg_recipients(szResourcePoolArg, respools, recipients);
		}
		/* if $RESOURCE_POOL_ARG was not supplied,add the recipients based on preference value */
		else
		{
			rcode = add_resourcepool_arg_recipients_as_per_preference(respools, recipients);
		}

	} /* end of if respools count > 0 */

	/* if no recipient argument resulted in mail addresses then the default behavior is
	 * to notify the tasks reviewers
	 */
	if ((rcode == ITK_ok) && (recipients != 0 && recipients->count == 0 && mail_addresses->count == 0))
	{
		rcode = add_recipients_for_token(msg.task, "$REVIEWERS", recipients);
	}

	/* check to see if any $RESOURCE_POOL_ARG was supplied as recipient*/
	if (szResourcePoolArg[0] != 0)
	{
		/* If a resource pool token was used then convert the Resource Pool
		 * Assignments to users mail addresses, taking into account the other
		 * Token�s used in the handler argument list
		 */

		rcode = add_recipients_for_token(msg.task, (const char*)szResourcePoolArg, recipients);
	}
	/* if $RESOURCE_POOL_ARG was not supplied,add the recipients based on preference value */
	else
	{
		/* no resource pool token used then convert ResourcePool assignments
		 * to mail addresses based on site preference setting and other tokens
		 * used in the handler argument list
		 */

		rcode = add_resource_pool_recipients_as_per_preference(msg.task, recipients);
	}

	MEM_free(sep);
	sep = 0;
	return (rcode);
}
/*-------------------------------------------------------------------*/
/* This function will read the value of preference
 * and select the recipients from resource pool depending upon the value of preference.
 */
int add_resource_pool_recipients_as_per_preference(tag_t task, counted_tag_list_t* recipients)
{
	int errorCode = ITK_ok;

	int    res_count = 0;
	tag_t* res_tags = 0;     /* needs MEM_free() */

	/* get the resource pool recipients if not already added using $RESOURCE_POOL_XYZ*/
	errorCode = EPM_add_resource_pool_recipients_for_preference(task, &res_count, &res_tags);

	if ((errorCode == ITK_ok) && (res_tags != 0))
	{
		int inx = 0;

		for (inx = 0; ((inx < res_count) && (errorCode == ITK_ok)); inx++)
		{
			if (errorCode == ITK_ok)
			{
				errorCode = EPM__add_to_tag_list(res_tags[inx], recipients);
			}

		} /* for */

		MEM_free(res_tags);
		res_tags = 0;

	} /* if (res_tags != 0) */

	return errorCode;
}
logical isResourcePoolArg(const char* value)
{
	logical bResPoolFound = false;

	if (value != 0)
	{
		if (strcmp(value, RESOURCE_POOL_ALL) == 0)
		{
			bResPoolFound = true;
		}
		else if (strcmp(value, RESOURCE_POOL_NONE) == 0)
		{
			bResPoolFound = true;
		}
		else if (strcmp(value, RESOURCE_POOL_SUBSCRIBED) == 0)
		{
			bResPoolFound = true;
		}
	}

	return bResPoolFound;
}

static int add_resourcepool_arg_recipients(char* szResourcePoolArg, counted_tag_list_t* respools, counted_tag_list_t* receiverList)
{
	int rcode = ITK_ok;

	int indx = 0;
	int jndx = 0;

	int   gmcount = 0;
	tag_t* gm_tags = 0;

	if ((strcmp(szResourcePoolArg, RESOURCE_POOL_ALL) == 0) || (tc_strcasecmp(szResourcePoolArg, "all") == 0))
	{
		// get group members for each resource pool.
		for (indx = 0; ((indx < respools->count) && (rcode == ITK_ok)); indx++)
		{
			rcode = EPM__ask_groupmembers_for_resource_pool(respools->list[indx], &gmcount, &gm_tags);

			if ((rcode == ITK_ok) && (gm_tags != 0))
			{
				tag_t user_tag = NULLTAG;

				// get user for each group member
				for (jndx = 0; jndx < gmcount; jndx++)
				{
					user_tag = NULLTAG;

					if ((rcode = SA_ask_groupmember_user(gm_tags[jndx], &user_tag)) == ITK_ok)
					{
						// add user to the recipient list.
						rcode = EPM__add_to_tag_list(user_tag, receiverList);

					} // end if SA_ask_groupmember_user()
				}
			}

			MEM_free(gm_tags);

			gmcount = 0;
			gm_tags = 0;

		} // for respools->count

	} // RESOURCE_POOL_ALL
	else if ((strcmp(szResourcePoolArg, RESOURCE_POOL_SUBSCRIBED) == 0) || (tc_strcasecmp(szResourcePoolArg, "subscribed") == 0))
	{
		int   u_count = 0;
		tag_t* u_tags = 0;

		//for each resource pool find the subscribers ( user tags ).
		for (indx = 0; ((indx < respools->count) && (rcode == ITK_ok)); indx++)
		{
			rcode = EPM_ask_resource_pool_subscribers(respools->list[indx], &u_count, &u_tags);

			if ((rcode == ITK_ok) && (u_tags != 0))
			{
				for (jndx = 0; jndx < u_count; jndx++)
				{
					// add user to the recipient list.
					rcode = EPM__add_to_tag_list(u_tags[jndx], receiverList);
				}
			}

			// free the u_tags
			MEM_free(u_tags);

			u_count = 0;
			u_tags = 0;

		} // for respools->count

	} // RESOURCE_POOL_SUBSCRIBED

	return rcode;
}
/* This function will find all groupmember tags who are members of group/role combination */
int EPM__ask_groupmembers_for_resource_pool(tag_t res_pool, int* groupmember_count, tag_t** groupmember_tags)
{
	int retcode = ITK_ok;

	// store resource pool info here
	tag_t   the_group = NULLTAG;
	tag_t   the_role = NULLTAG;
	logical allow_sub_group = false;

	// store group member info here
	int    num_of_members = 0;
	tag_t* member_tags = 0;

	// initialize out params..
	*groupmember_count = 0;
	*groupmember_tags = 0;

	// get the group and role tag for resource pool
	retcode = EPM_ask_resource_pool_group_role(res_pool, &the_group, &the_role, &allow_sub_group);

	if (retcode != ITK_ok)
	{
		return retcode;
	}

	// get the list of users for that group role combination
	if (NULLTAG == the_role)
	{
		retcode = SA_find_groupmembers_by_group(the_group, &num_of_members, &member_tags);
	}
	else
	{
		retcode = SA_find_groupmember_by_role(the_role, the_group, &num_of_members, &member_tags);
	}

	if (retcode != ITK_ok)
	{
		return retcode;
	}

	*groupmember_count = num_of_members;
	*groupmember_tags = member_tags;

	return retcode;
}





// This function will read the value of preference
// and select the recipients from resource pool depending upon the value of preference.
static int add_resourcepool_arg_recipients_as_per_preference(counted_tag_list_t* respools, counted_tag_list_t* receiverList)
{
	int errorCode = ITK_ok;
	char* pref_value = 0;

	/* get the resource pool preference value*/
	errorCode = ask_resource_pool_preference(&pref_value);

	/* call add_resourcepool_arg_recipients with preference value */
	if (errorCode == ITK_ok)
	{
		add_resourcepool_arg_recipients(pref_value, respools, receiverList);
	}

	return errorCode;
}

/*************************************************************************************
 * This itk will return value for preference "EPM_resource_pool_recipients".
 * Valid preference values are "all",  "none" and "subscribed";
 *************************************************************************************/
static int ask_resource_pool_preference(
	char** the_value)     /* <O> */
{
	int errorCode = ITK_ok;
	const char* preference_name = "EPM_resource_pool_recipients";
	char* rp_value = 0;


	/* -- place a markpoint.. */
	int theMarkpoint;


	*the_value = 0;

	/* 1.10 set the error protect mark,in case the preference is not defined,
	 *    the error should not be reported. and default option should be executed.
	*/
	EMH_set_protect_mark(&theMarkpoint);
	/* 1.40 read the value of preference. */
	errorCode = PREF_ask_char_value(preference_name, 0, &rp_value);

	/* 1.50
	 * when preference is not found error code would be PF_NOTFOUND.
	 * clear the error stack ( to avoid PF_NOTFOUND being stored into
	 * ERROR_Store() ).
	 */
	if (errorCode != ITK_ok)
	{
		EMH_clear_errors();
		errorCode = ITK_ok;
	}

	if (errorCode == ITK_ok && rp_value != 0)
	{
		if ((*the_value = (char*)MEM_alloc(strlen(rp_value) + 1)) == NULL)
			errorCode = SS_NOMEM;
		else
		{
			strcpy(*the_value, rp_value);
		}
	}

	MEM_free(rp_value);

	EMH_clear_protect_mark(theMarkpoint);
	return errorCode;
}
int add_recipients_for_token(tag_t task, const char* token, counted_tag_list_t* recipients)
{
	int rcode = ITK_ok;

	int   count = 0;
	tag_t* resp_tags = 0;
	int   inx = 0;

	/* ahujak : call EPM_ask_recipients_for_token() here */
	rcode = EPM_ask_recipients_for_token(task, token, &count, &resp_tags);

	for (inx = 0; ((inx < count) && (rcode == ITK_ok)); inx++)
	{
		if (rcode == ITK_ok)
		{
			rcode = EPM__add_to_tag_list(resp_tags[inx], recipients);
		}
	}

	MEM_free(resp_tags);

	return rcode;
}
/*---------------------------------------------------------------------------*/
static int process_aliaslist_recipient(tag_t alist,                 /* <I> */
	counted_list_t* mail_addresses   /* <OF> */
)
/*
 * Description:
 *         This function takes an alias list name, the alias list may contain
 *         AliasList names, TC user names, OS user names and Email IDs.
 *         This function will create a list of Email IDs/OS names given an alias
 *         list.
 *
 * Parameters:
 *         alist <O>
 */
{
	int rcode = ITK_ok;
	int add_count = 0;
	char** tmp_add = NULL;

	rcode = MAIL_ask_alias_list_members(alist, &add_count, &tmp_add);

	if (rcode == ITK_ok)
	{
		int inx = 0;

		for (inx = 0; inx < add_count; inx++)
		{

			// Check to see if this is an embedded alias list. If it is, then
			// recursively process it. If it isn't then add the name to the
			// recipient list.

			tag_t alist = NULLTAG;
			rcode = MAIL_find_alias_list2((const char*)tmp_add[inx], &alist);
			if (rcode == ITK_ok && alist != NULLTAG)
			{
				rcode = process_aliaslist_recipient(alist, mail_addresses);
			}
			else
			{
				// ahujak : The tmp_add could be a TC user, if its TCUser then
				// get the email id for TC user,
				// else assume it to be an OS user.
				// PR 6040910: dasatish It could be a TC Group as well
				tag_t the_user = NULLTAG;
				tag_t the_group = NULLTAG;
				char* the_email = 0;
				logical group_found = false;
				int user_status = 1;

				// lets see if tmp_add is a TC user or a group ...
				if (((rcode = SA_find_user2(tmp_add[inx], &the_user)) == ITK_ok)
					&& (the_user != NULLTAG)
					)
				{
					// get the email address for TC user
					rcode = EPM_get_user_email_addr(the_user, &the_email);

					//PR#1797751 Email notification sent to inactive users
					if ((SA_get_user_status(the_user, &user_status) == ITK_ok) && user_status == 0)
					{
						if ((rcode == ITK_ok) && (the_email != 0))
						{
							rcode = EPM_add_to_list(mail_addresses, the_email);
						}
					}
				}
				else if (((rcode = SA_find_group(tmp_add[inx], &the_group)) == ITK_ok) && (the_group != NULLTAG))
				{
					//support Group in the list
					int groupmember_count = 0;
					int inx_num = 0;
					tag_t* groupmember_tags = NULL;     /* MEM_free this */
					char* groupName = tmp_add[inx];

					rcode = SA_find_groupmember_by_rolename(NULL, groupName, NULL, &groupmember_count, &groupmember_tags);
					if (rcode == ITK_ok && groupmember_count > 0)
					{
						int   user_count = 0;
						tag_t* user_tags = NULL;
						rcode = EPM_get_users_for_group_members(groupmember_count, groupmember_tags, &user_count, &user_tags);
						if (rcode == ITK_ok)
						{
							for (inx_num = 0; inx_num < user_count; inx_num++)
							{
								char* the_useremail = 0;
								rcode = EPM_get_user_email_addr(user_tags[inx_num], &the_useremail);
								user_status = 1;
								if ((SA_get_user_status(user_tags[inx_num], &user_status) == ITK_ok) && user_status == 0)
								{
									if ((rcode == ITK_ok) && (the_useremail != 0))
									{
										rcode = EPM_add_to_list(mail_addresses, the_useremail);
									}
								}
							}
						}
						SAFE_SM_FREE(user_tags);
					}
					SAFE_SM_FREE(groupmember_tags);
				}

				// if not assume it to be an OS user/external Email ID..
				// also check if a group was found
				if ((the_user == NULLTAG) || (the_email == 0) && !group_found)
				{
					rcode = EPM_add_to_list(mail_addresses, tmp_add[inx]);
				}

				MEM_free(the_email);
			}
			MEM_free(tmp_add[inx]);
		}
		SAFE_SM_FREE(tmp_add);
	}

	return rcode;

}

/*************************************************************************************/
static int process_aliaslist_get_group_members(tag_t alist,                 /* <I> */
	counted_tag_list_t* gm_list   /* <OF> */
)
/*
 * Description:
 *         This function takes an alias list name, the alias list may contain
 *         AliasList names, TC user names, OS user names and Email IDs.
 *         This function will create a list of Email IDs/OS names given an alias
 *         list.
 *
 * Parameters:
 *         alist <O>
 */
{
	int rcode = ITK_ok;
	int add_count = 0;
	char** tmp_add = NULL;

	rcode = MAIL_ask_alias_list_members(alist, &add_count, &tmp_add);

	if (rcode == ITK_ok)
	{
		int inx = 0;

		for (inx = 0; inx < add_count; inx++)
		{

			// Check to see if this is an embedded alias list. If it is, then
			// recursively process it. If it isn't then add the name to the
			// recipient list.

			tag_t alist = NULLTAG;
			rcode = MAIL_find_alias_list2((const char*)tmp_add[inx], &alist);
			if (rcode == ITK_ok && alist != NULLTAG)
			{
				rcode = process_aliaslist_get_group_members(alist, gm_list);
			}
			else
			{
				tag_t the_user = NULLTAG;
				tag_t the_group = NULLTAG;

				// lets see if tmp_add is a TC user...
				if (((rcode = SA_find_user2(tmp_add[inx], &the_user)) == ITK_ok)
					&& (the_user != NULLTAG)
					)
				{
					/* get group member for the user */
					tag_t group_member = NULLTAG;

					rcode = get_default_group_member_for_user(the_user, &group_member);

					rcode = EPM__add_to_tag_list(group_member, gm_list);
				}
				else if (((rcode = SA_find_group(tmp_add[inx], &the_group)) == ITK_ok) && (the_group != NULLTAG))
				{
					//support Group in the list
					int groupmember_count = 0;
					int inx_num = 0;
					tag_t* groupmember_tags = NULL;     /* MEM_free this */
					char* groupName = tmp_add[inx];

					if (SA_find_groupmember_by_rolename(NULL, groupName, NULL, &groupmember_count, &groupmember_tags) == ITK_ok)
					{
						for (inx_num = 0; inx_num < groupmember_count; inx_num++)
						{
							EPM__add_to_tag_list(groupmember_tags[inx_num], gm_list);
						}
					}
					SAFE_SM_FREE(groupmember_tags);
				}

			}
			MEM_free(tmp_add[inx]);
		}
		SAFE_SM_FREE(tmp_add);
	}

	return rcode;

}

/*******************************************************************************/

/*---------------------------------------------------------------------------*/
static int process_dlist_recipient(tag_t dlist,                  /* <I> */
	counted_tag_list_t* recipients        /* <OF> */
)
/* Description:
 *         This function takes a distribution list name and loads
 *         the os_address array with the os addresses of each user
 *         in the specified distribution list
 *
 */
{
	int rcode = ITK_ok;
	int members_count;
	int ictr;
	tag_t* members = NULL;
	tag_t class_id_of_inst = null_tag;
	static tag_t user_class_id = null_tag;
	static tag_t group_class_id = null_tag;
	static tag_t groupmember_class_id = null_tag;
	static tag_t dlist_class_id = null_tag;

	if (user_class_id == null_tag)
	{
		rcode = POM_class_id_of_class(USER_CLASS_NAME, &user_class_id);
	}

	if ((rcode == ITK_ok) && (group_class_id == null_tag))
	{
		rcode = POM_class_id_of_class(GROUP_CLASS_NAME, &group_class_id);
	}

	if ((rcode == ITK_ok) && (dlist_class_id == null_tag))
	{
		rcode = POM_class_id_of_class(DLIST_CLASS_NAME, &dlist_class_id);
	}

	if ((rcode == ITK_ok) && (groupmember_class_id == null_tag))
	{
		rcode = POM_class_id_of_class(GROUPMEMBER_CLASS_NAME, &groupmember_class_id);
	}

	rcode = MAIL_ask_dist_list_members(dlist, &members_count, &members);

	for (ictr = 0; (rcode == ITK_ok) && (ictr < members_count); ictr++)
	{
		rcode = POM_class_of_instance(members[ictr], &class_id_of_inst);

		if ((rcode == ITK_ok) && (class_id_of_inst != null_tag))
		{
			char* class_name = NULL;
			rcode = POM_name_of_class(class_id_of_inst, &class_name);
			if (class_id_of_inst == user_class_id)
			{
				rcode = EPM__add_to_tag_list(members[ictr], recipients);
			}
			else if (class_id_of_inst == group_class_id)
			{
				rcode = process_group_recipient(members[ictr], recipients);
			}
			else if (class_id_of_inst == groupmember_class_id)
			{
				/* <KARIM>I am adding groupmember loop to supprt Group member
				 * objects in the Distribution list.
				 */
				rcode = process_groupmember_recipient(members[ictr], recipients);
			}
			else if (class_id_of_inst == dlist_class_id)
			{
				rcode = process_dlist_recipient(members[ictr], recipients);
			}
			else
			{
				rcode = POM_invalid_class_id;
			}
		}
	}

	SAFE_SM_FREE(members);

	return (rcode);
}

static int get_default_group_member_for_user(tag_t user_tag, tag_t* group_member)
{
	int status = ITK_ok;

	tag_t currentUserTag = user_tag;
	tag_t defaultGroupTag = NULL_TAG;
	tag_t defaultRoleTag = NULL_TAG;

	scoped_smptr<char>  groupName;
	scoped_smptr<char> roleName;
	scoped_smptr<char> userName;

	int groupmember_count = 0;
	tag_t* groupmember_tags = NULL;     /* MEM_free this */


	status = SA_ask_user_login_group(currentUserTag, &defaultGroupTag);
	if (status != ITK_ok || defaultGroupTag == 0)
		return status;

	status = SA_ask_group_default_role(defaultGroupTag, &defaultRoleTag);
	if (status != ITK_ok || defaultRoleTag == 0)
		return status;

	status = SA_ask_user_identifier2(currentUserTag, &userName);
	if (status != ITK_ok)
		return status;

	status = SA_ask_group_name2(defaultGroupTag, &groupName);
	if (status != ITK_ok)
		return status;

	status = SA_ask_role_name2(defaultRoleTag, &roleName);
	if (status != ITK_ok)
		return status;

	status = SA_find_groupmember_by_rolename(roleName.get(), groupName.get(), userName.getString(),
		&groupmember_count, &groupmember_tags);
	if (status != ITK_ok)
		return status;

	if (groupmember_count == 1)
		*group_member = groupmember_tags[0];

	MEM_free(groupmember_tags);

	return status;
}
static int process_groupmember_recipient(tag_t groupmember_tag, counted_tag_list_t* recipients)
/* Description:
 *         This function takes a groupmember tag and loads the os_address array
 *         with the os address of the corresponding user.
 */
{
	int rcode = ITK_ok;
	tag_t user_tag = null_tag;

	rcode = SA_ask_groupmember_user(groupmember_tag,
		&user_tag
	);
	if (rcode == ITK_ok)
	{
		rcode = EPM__add_to_tag_list(user_tag, recipients);
	}

	return (rcode);
}

/*---------------------------------------------------------------------------*/
static int process_role_recipient(char* role_name,
	counted_tag_list_t* recipients
)
/* Description:
 *         This function takes a role name and loads the os_address array
 *         with the os addresses of each user in the specified role
 *
 */
{
	int rcode = ITK_ok;
	int cntr = 0;
	int num_of_groupmembers = 0;
	tag_t* groupmember_list = NULL;
	tag_t user_tag = null_tag;


	rcode = SA_find_groupmember_by_rolename(role_name, NULL, NULL,
		&num_of_groupmembers,
		&groupmember_list
	);

	for (cntr = 0; rcode == ITK_ok && cntr < num_of_groupmembers;
		cntr++
		)
	{
		rcode = SA_ask_groupmember_user(groupmember_list[cntr],
			&user_tag
		);
		if (rcode == ITK_ok)
		{
			rcode = EPM__add_to_tag_list(user_tag, recipients);
		}
	}

	SAFE_SM_FREE(groupmember_list);

	return (rcode);
}


/*---------------------------------------------------------------------------*/
/*
 *  description: this function will take a string value that can
 *               contain the data_type:value pair and resolve that into
 *               the os_address.
 */
static int ask_os_address(const char* value,  /* <I>  */
	tag_t task,                            /* <I> */
	counted_tag_list_t* recipients,        /* <OF> */
	counted_list_t* mail_addresses,     /* <OF> */
	counted_tag_list_t* respools        /* <OF> */
)
{
	int rcode = ITK_ok;
	char* data_type = NULL;                  /* MEM_free this */
	char* data_value = NULL;                 /* MEM_free this */
	char* normal_value = NULL;               /* MEM_free this */
	char* normal_value1 = NULL;
	tag_t user_tag = null_tag;
	tag_t dlist = null_tag;
	tag_t value_tag = null_tag;

	/*<jiho> PR4169141 April 16, 2001 */
	if (value == NULL)
		return EPM_invalid_argument;

	if (value[0] == '$')
	{
		int   count = 0;
		tag_t* resp_tags = 0;
		int   inx = 0;

		/* ahujak : call EPM_ask_recipients_for_token() here */
		rcode = EPM_ask_recipients_for_token(task, value, &count, &resp_tags);

		for (inx = 0; ((inx < count) && (rcode == ITK_ok)); inx++)
		{
			if (rcode == ITK_ok)
			{
				rcode = EPM__add_to_tag_list(resp_tags[inx], recipients);
			}

		}

		MEM_free(resp_tags);
		resp_tags = 0;

		if (count == 0)
		{
			int   gmcount = 0;
			tag_t* gmtags = 0;
			int   rpcount = 0;
			tag_t* rptags = 0;

			rcode = EPM_ask_participants_for_token(task, value, &gmcount, &gmtags, &rpcount, &rptags);

			if (rcode == ITK_ok)
			{
				/* get users for group members and add them to receiverList */

				int   userscount = 0;
				tag_t* userstags = 0; // TODO MEM_free() ??
				rcode = EPM_get_users_for_group_members(gmcount, gmtags, &userscount, &userstags);

				if (rcode == ITK_ok)
				{
					for (inx = 0; ((inx < userscount) && (rcode == ITK_ok)); inx++)
					{
						rcode = EPM__add_to_tag_list(userstags[inx], recipients);
					}
				}

				/* add resource pool tags to respools list*/
				for (inx = 0; ((inx < rpcount) && (rcode == ITK_ok)); inx++)
				{
					rcode = EPM__add_to_tag_list(rptags[inx], respools);
				}
			}

		} // count == 0

		return rcode;

	}
	else
	{
		rcode = EPM_substitute_keyword(value, &normal_value1);
		if (rcode != ITK_ok)
			return rcode;

		//PR2151906: process keywords for resourcepool
		rcode = EPM_substitute_task_keyword(task, normal_value1, &normal_value);
		SAFE_SM_FREE(normal_value1); // normla_value1 wil no more be required , so free the space

		if (rcode != ITK_ok)
			return rcode;


		rcode = EPM__ask_data_type_and_value(normal_value, &data_type, &data_value);
		if (tc_strcmp(data_type, "Owner") == 0)
			rcode = ITK_ok;
	}

	if (rcode == ITK_ok)
	{
		if (tc_strcasecmp(data_type, "OS") == 0)
		{
			/* <Vilas> <19-July-2005
			 * Remove const char* typecast for data_value
			 */
			EPM_add_to_list(mail_addresses, data_value);
		}
		else if (tc_strcasecmp(data_type, "person") == 0)
		{
			char* email_address = 0;    // invoke MEM_free()

			/* get person's email address from person tag*/
			if ((rcode = EPM_get_person_email_addr(data_value, &email_address)) != ITK_ok)
			{
				return rcode;
			}

			if ((rcode == ITK_ok) && (email_address != 0))
			{
				EPM_add_to_list(mail_addresses, email_address);
			}

			MEM_free(email_address);
		}
		else if (tc_strcasecmp(data_type, "Group") == 0)
		{
			/* do the group thing */
			int nGroups;
			tag_t* groupTags;
			rcode = POM_find_h_groups(data_value, NULLTAG, &nGroups, &groupTags);
			if (rcode == ITK_ok && nGroups > 0)
			{
				int inx;
				for (inx = 0; inx < nGroups; inx++)
				{
					rcode = process_group_recipient(groupTags[inx], recipients);
				}
				MEM_free(groupTags);
			}

		}
		else if (tc_strcasecmp(data_type, "Role") == 0)
		{
			/* do the role thing */
			if (strcmp(data_value, "$REVIEWERS") == 0)
			{
				rcode = add_recipients_for_token(task, data_value, recipients);
			}
			else
			{
				rcode = process_role_recipient(data_value, recipients);
			}
		}
		else if ((tc_strcasecmp(data_type, "allmembers") == 0))
		{
			/* add all users who belong to the specified group/role combination */
			char* groupName = 0;
			char* roleName = 0;
			logical allowSubGroups = false;
			logical all_members = false;

			/* use EPM_parse_reviewers to parse the string in Group::Role format and get the group and role names */
			rcode = EPM_parse_reviewers((char*)data_value, &groupName, &allowSubGroups, &roleName, &all_members);

			// PR6366195 Don't try to manipulate groupName string in "else" if it is 0.  Causes server to crash.
			if ((groupName != 0 && strlen(groupName) == 0) || groupName == 0)
			{
				groupName = 0;
			}
			else
			{
				//include sub groups as well.
				// PR6366195 Use alloc instead of realloc - caused server crash.
				char* temp1 = (char*)MEM_alloc(strlen(groupName) + 3);
				temp1[0] = 0;

				tc_strcat(temp1, groupName);

				tc_strcat(temp1, "++");
				MEM_free(groupName);
				groupName = temp1;
			}
			if (roleName != 0 && strlen(roleName) == 0)
			{
				roleName = 0;
			}
			if (rcode == ITK_ok)
			{
				int   num_of_members = 0;
				tag_t* member_tags = 0;

				rcode = SA_find_groupmember_by_rolename(roleName, groupName, 0, &num_of_members, &member_tags);
				if (ITK_ok == rcode && num_of_members > 0)
				{
					int cntr = 0;
					for (cntr = 0; rcode == ITK_ok && cntr < num_of_members; cntr++)
					{
						tag_t user_tag = NULLTAG;
						rcode = SA_ask_groupmember_user(member_tags[cntr], &user_tag);

						if (ITK_ok == rcode)
						{
							rcode = EPM__add_to_tag_list(user_tag, recipients);
						}
						else
						{
							rcode = SA_finding_user;
						}
					}
				}
				MEM_free(member_tags);
			}
		}
		else if ((tc_strcasecmp(data_type, "RoleInGroup") == 0))
		{
			char** strings = 0;
			int num_strings = 0;
			char* groupName = 0;
			char* roleName = 0;
			tag_t* member_tags = 0;
			int num_of_members = 0;
			int ii = 0;
			EPM__parse_string((char*)data_value, (char*)"::", &num_strings, &strings);
			if (num_strings == 2)
			{
				groupName = strings[0];
				roleName = strings[1];
				rcode = SA_find_groupmember_by_rolename(roleName, groupName, 0, &num_of_members, &member_tags);
			}
			if (ITK_ok == rcode && num_of_members > 0)
			{
				int cntr = 0;
				for (cntr = 0; rcode == ITK_ok && cntr < num_of_members; cntr++)
				{
					tag_t user_tag = NULLTAG;
					rcode = SA_ask_groupmember_user(member_tags[cntr], &user_tag);

					if (ITK_ok == rcode)
					{
						rcode = EPM__add_to_tag_list(user_tag, recipients);
					}
					else
					{
						rcode = SA_finding_user;
					}
				}
			}
			MEM_free(member_tags);
			member_tags = 0;
			for (ii = 0; ii < num_strings; ii++)
			{
				MEM_free(strings[ii]);
				strings[ii] = 0;
			}
			MEM_free(strings);
			strings = 0;
		}
		else if (tc_strcasecmp(data_type, "resourcepool") == 0)
		{
			tag_t rp_tag = NULLTAG;

			rcode = EPM_parse_resource_pool(data_value, &rp_tag);

			if (rcode == ITK_ok)
			{
				rcode = EPM__add_to_tag_list(rp_tag, respools);
			}
		} // resourcepool
		else if (tc_strcasecmp(data_type, DLIST_CLASS_NAME) == 0)
		{
			/* do the dl thing */
			rcode = MAIL_find_distribution_list2(data_value, &dlist);
			if (rcode == ITK_ok)
			{
				if (dlist != null_tag)
				{
					rcode = process_dlist_recipient(dlist, recipients);
				}
				else
				{
					rcode = WSOUIF_object_not_found;
				}
			}
			// if DistributionList is not found search for AliasList
			if (rcode == WSOUIF_object_not_found)
			{
				tag_t alist = NULLTAG;

				rcode = MAIL_find_alias_list2((const char*)data_value, &alist);
				if (rcode == ITK_ok)
				{
					if (alist != null_tag)
					{
						rcode = process_aliaslist_recipient(alist, mail_addresses);
					}
					else
					{
						rcode = WSOUIF_object_not_found;
					}
				}
			}
		}
		else if (tc_strcasecmp(data_type, "User") == 0)
		{
			/* do the user thing */
			rcode = SA_find_user2((const char*)data_value, &user_tag);

			if (rcode == ITK_ok)
			{
				if (user_tag != null_tag)
				{
					rcode = EPM__add_to_tag_list(user_tag, recipients);
				}
				else
				{
					rcode = SA_finding_user;
				}
			}
		}
		else if (tc_strcasecmp(data_type, "Owner") == 0)
		{
			//rcode = get_property(task, "owning_user", &value_tag);
			rcode = AOM_ask_value_tag(task, "owning_user", &value_tag);
			if (rcode == ITK_ok)
			{
				if (value_tag != null_tag)
				{
					rcode = EPM__add_to_tag_list(value_tag, recipients);
				}
				else
				{
					rcode = SA_finding_user;
				}
			}
		}
		else if (tc_strcasecmp(data_type, "Responsible_Party") == 0)
		{
			//rcode = get_property(task, "responsible_party", &value_tag);
			rcode = AOM_ask_value_tag(task, "responsible_party", &value_tag);
			if (rcode == ITK_ok)
			{
				if (value_tag != null_tag)
				{
					rcode = EPM__add_to_tag_list(value_tag, recipients);
				}
				else
				{
					rcode = SA_finding_user;
				}
			}
		}
		else
		{
			rcode = EPM_invalid_argument;
		}
	}

	SAFE_SM_FREE(data_type);
	SAFE_SM_FREE(data_value);
	SAFE_SM_FREE(normal_value);

	return (rcode);
}
static int process_group_recipient(tag_t group_tag, counted_tag_list_t* recipients)
/* Description:
 *         This function takes a group name and loads the os_address array
 *         with the os addresses of each user in the specified group
 *
 */
{
	int rcode = ITK_ok;
	int num_of_members = 0;
	int cntr = 0;
	tag_t user_tag = null_tag;
	tag_t* groupmember_tag = NULL;

	rcode = SA_find_groupmembers_by_group(group_tag, &num_of_members, &groupmember_tag);

	for (cntr = 0; rcode == ITK_ok && cntr < num_of_members; cntr++)
	{
		rcode = SA_ask_groupmember_user(groupmember_tag[cntr], &user_tag);
		if (rcode == ITK_ok)
		{
			rcode = EPM__add_to_tag_list(user_tag, recipients);
		}
	}

	SAFE_SM_FREE(groupmember_tag);

	return (rcode);
}

static int write_mail_body(char* notifyMessagePref, tag_t curRev, char* tmp_file_name)
{
	int PLM_RETURN = ITK_ok;
	int valueCount = 0;

	char** messageLinesMap = NULL;
	char** notify_list = NULL;	// store the mutiple parced values
	char subject[250] = "";
	char** messageBody = NULL;
	int messageBodyCount = 0;
	char* object_string = NULL;
	char envelopName[WSO_desc_size_c + 1] = "";
	tag_t envelop_tag;
	char* user_file_name = NULL;
	char  errorText[MAX_ERROR_MESSAGE] = "";
	int messageLinesMapCount = 1;
	char awcShowObjectURL[WSO_name_size_c + 1];
	char* pszString = NULL;
	char* szPrefValue = NULL;

	awcShowObjectURL[0] = 0;

	//Build ActiveWorkspace URL to object UID
	PREF_ask_char_value("ActiveWorkspaceHosting.NX.URL", 0, &szPrefValue);
	if (szPrefValue != NULL)
		tc_strcat(awcShowObjectURL, szPrefValue);
	tc_strcat(awcShowObjectURL, "/#/com.siemens.splm.clientfx.tcui.xrt.showObject?uid=");
	POM_tag_to_uid(curRev, &pszString);
	if (pszString != NULL)
		tc_strcat(awcShowObjectURL, pszString);



	PLM_RETURN = PREF_ask_value_count(notifyMessagePref, &valueCount);
	HANDLE_ERROR("PREF_ask_value_count", PLM_RETURN);
	//FAILURE_CLEANUP(PLM_RETURN);

	if (valueCount <= 0)
	{
		sprintf(errorText, "ERROR notifypref not found:: [%s]\n", notifyMessagePref);
		ERROR_STORE(errorText, 36000);
		PLM4_DEBUG(TC_write_syslog("ERROR [%s] \n", errorText); )
			return false;
	}

	if (valueCount > 0)
	{
		PLM4_DEBUG(TC_write_syslog(" notifypref :: [%s]\n", notifyMessagePref));
		PLM_RETURN = PREF_ask_char_values(notifyMessagePref, &messageLinesMapCount, &messageLinesMap);
		HANDLE_ERROR("PREF_ask_char_values", PLM_RETURN);
		//FAILURE_CLEANUP(PLM_RETURN);
	}


	messageBody = (char**)MEM_alloc(sizeof(char*));
	for (int ii = 0; ii < messageLinesMapCount; ii++)
	{
		char** thisLineMap = NULL;	// store the mutiple parced values
		int  thisLineMapCount = 0;
		int bb = 0;
		PLM4_DEBUG(TC_write_syslog(" messageLinesMap:: [%d] [%s]\n", ii, messageLinesMap[ii]));

		thisLineMapCount = parseData(messageLinesMap[ii], (char*)"+", &thisLineMap);
		// now we have the number of elements
		for (bb = 0; bb < thisLineMapCount; bb++)
		{
			messageBodyCount++;
			messageBody = (char**)MEM_realloc(messageBody, messageBodyCount * sizeof(char*));

			// if quoted static string
			if (strstr(thisLineMap[bb], "\"") != NULL)
			{
				char* trimedString = replace_char_in_string(thisLineMap[bb], '"', ' ');
				PLM4_DEBUG(TC_write_syslog(" trimedString:: [%d] [%s]\n", bb, trimedString));

				messageBody[messageBodyCount - 1] = (char*)MEM_alloc((int)sizeof(char) * ((int)strlen(trimedString) + 2)); // add space for new line
				strcpy(messageBody[messageBodyCount - 1], trimedString);
				my_free(trimedString);
			} // end if (strstr(thisLineMap[bb], "\"") != NULL)

			else if (strstr(thisLineMap[bb], "IR:") != NULL)  //  get the attrubute value
			{
				char** thisAttributeMap = NULL;	// store the mutiple parced values
				int  thisAttributeCount = 0;
				// parse the IR: away to get the attribute nname
				PLM4_DEBUG(TC_write_syslog(" Get line map:: [%d] [%s]\n", bb, thisLineMap[bb]));

				thisAttributeCount = parseData(thisLineMap[bb], (char*)":", &thisAttributeMap);
				if (thisAttributeCount == 2)
				{
					char** thisValue = NULL;
					int numThisValue = 0;
					int newLength = 0;
					// get values and compare
					PLM4_DEBUG(TC_write_syslog(" Get Value map::[%s]\n", thisAttributeMap[1]));

					PLM_RETURN = AOM_ask_displayable_values(curRev, (const char*)thisAttributeMap[1], &numThisValue, &thisValue);
					HANDLE_ERROR("AOM_ask_displayable_values", PLM_RETURN);
					//FAILURE_CLEANUP(PLM_RETURN);
					messageBody[messageBodyCount - 1] = (char*)MEM_alloc((int)sizeof(char) * ((int)strlen(thisValue[0]) + 3)); // add space between values
					sprintf(messageBody[messageBodyCount - 1], "%s ", thisValue[0]);
					PLM4_DEBUG(TC_write_syslog("messageBody:: [%d] [%s]\n", messageBodyCount, thisValue[0]));
					SAFE_FREE(thisValue);
				} // end 	if (thisLineMapCount == 2)
				clearParseArray(thisAttributeMap, thisAttributeCount);
			} // end 	else if (strstr(thisLineMap[bb], ":") != NULL)  //  get the attrubute value
			else
			{
				PLM4_DEBUG(TC_write_syslog(" Get line map:: [%d] [%s]\n", bb, thisLineMap[bb]));
				messageBody[messageBodyCount - 1] = (char*)MEM_alloc((int)sizeof(char) * ((int)strlen(thisLineMap[bb]) + 3)); // add space between values
				sprintf(messageBody[messageBodyCount - 1], "%s ", thisLineMap[bb]);
				PLM4_DEBUG(TC_write_syslog("messageBody:: [%d] [%s]\n", messageBodyCount, thisLineMap[bb]));
			}
		} // end for ( bb=0; bb < thisLineMapCount; bb++)

		clearParseArray(thisLineMap, thisLineMapCount);
		// add new line 
		if (thisLineMapCount > 0)  // after first element add newline
			sprintf(messageBody[messageBodyCount - 1], "%s", messageBody[messageBodyCount - 1]);

	} // end 	for (ii=0; ii < messageLinesMapCount; ii++)

	for (int count = 0; count < messageBodyCount; count++)
	{
		// see what is stored for debug
		PLM4_DEBUG(TC_write_syslog("Body Text Line : [%d] [%s]\n", count, messageBody[count]));
	}
	char* szVrMailFile = NULL;
	FILE* fpTempFile = NULL;
	char* szTempFile = NULL;

	szVrMailFile = USER_new_file_name("plm4_ml", "HTML", "html", 1);

	if (szVrMailFile != NULL)
	{
		PLM4_DEBUG(TC_write_syslog("szScriptFile [%s]\n", szVrMailFile));
		fpTempFile = fopen(szVrMailFile, "w");
		if (fpTempFile != NULL)
		{
			fprintf(fpTempFile, "<html>\n");
			fprintf(fpTempFile, "<head><style>.tableBordered{ border:1px solid Black; border-collapse:collapse; padding:2px; }</style></head>\n");
			fprintf(fpTempFile, "<body style=\"font-family:arial\">\n");
			fprintf(fpTempFile, "<div style=\"color:#448da6;font-weight:bold;margin-bottom:3px;\">Overview:</div> \n");
			fprintf(fpTempFile, "<table style =\"font-family:arial\">\n");
			int jx = 0;
			for (int i = 0; i < messageBodyCount / 2; i++)
			{
				fprintf(fpTempFile, "<tr>\n");
				fprintf(fpTempFile, "<td style =\"vertical-align:top;text-align:left;color:#808080;\">%s</td>\n", messageBody[jx]);
				fprintf(fpTempFile, "<td style =\"vertical-align:top;text-align:left;\">%s</td>\n", messageBody[jx + 1]);
				fprintf(fpTempFile, "</tr>\n");
				jx = jx + 2;
			}
			fprintf(fpTempFile, "</table>\n");
			fprintf(fpTempFile, "<br>\n");
			fprintf(fpTempFile, "<a href =\"%s\">Active Workspace </a>\n", awcShowObjectURL);
			fprintf(fpTempFile, "<br><br>\n");
			fprintf(fpTempFile, "<div style =\"font-weight:bold;color:#808080;\">This email was sent from Teamcenter.</div>\n");
			fprintf(fpTempFile, "</body>\n");
			fprintf(fpTempFile, "</html>\n");
			fclose(fpTempFile);
		}


		tc_strcpy(tmp_file_name, szVrMailFile);

	}
CLEAN_EXIT:
	return PLM_RETURN;

}
void release_string_array(int count, char** list)
{
	int inx;

	if (list == 0)
	{
		return;
	}

	for (inx = 0; inx < count; inx++)
	{
		SAFE_SM_FREE(list[inx]);
	}

	SAFE_SM_FREE(list);

	list = 0;
}
static int mailSendOSmail(const char* subject, counted_list_t receiverList, counted_list_t ccreceiverList, const char* mail_file_name)
{
	int rcode = ITK_ok;
	int inx = 0;
	char system_comm[BUFSIZ + 1];

	/* 4399740: Allow special characters in recipient field */
	int pref_count = 0;
	char* server_name = NULL;
	char* charset = NULL;
	int mark, ifail;

	char* toListFileName = NULL;
	FILE* toListFile = NULL;
	char* address = NULL;

	system_comm[0] = '\0';

	strcpy(system_comm, "%TC_BIN%\\tc_mail_smtp ");
	toListFileName = USER_new_file_name("to_email_addresses", "TEXT", "dat", 1);
	toListFile = fopen(toListFileName, "w");

	if (toListFile == NULL)
	{
		rcode = EPM_cannot_open_file;
	}
	else
	{
		/* write all email addresses from receiverList into new file */
		for (inx = 0; inx < receiverList.count; ++inx)
		{
			address = receiverList.list[inx];

			if (address != 0)
				fprintf(toListFile, "%s\n", address);

			/* ahujak : The memory is being freed in CR_notify function, do not free it here */
			/* MEM_free(address); */
		}

		if (receiverList.count > 0)
		{
			strcat(system_comm, " -to_list_file=\"");
			strcat(system_comm, toListFileName);
			strcat(system_comm, "\" ");
		}

		fclose(toListFile);
	}

	strcat(system_comm, " -subject=");
	strcat(system_comm, "\"");
	strcat(system_comm, subject);
	strcat(system_comm, "\" ");

	EMH_set_protect_mark(&mark);
	/*int nCC = 0;
	char** ccEmails = NULL;
	AOM_ask_value_strings(vr_item_revision, "plm4_add_cc_recipients", &nCC, &ccEmails);
	for (int inx = 0; inx < nCC; inx++)
	{
		tc_strcat(system_comm, " -cc=\"");
		tc_strcat(system_comm, ccEmails[inx]);
		tc_strcat(system_comm, "\" ");

	}*/
	for (int icx = 0; icx < ccreceiverList.count; icx++)
	{
		tc_strcat(system_comm, " -cc=\"");
		tc_strcat(system_comm, ccreceiverList.list[icx]);
		tc_strcat(system_comm, "\" ");

	}
	/*tc_strcat(system_comm, " -to=\"");
	tc_strcat(system_comm, to_address);
	tc_strcat(system_comm, "\" ");
	*/
	/* check if any preferences are defined to specify the Mail server */
	ifail = PREF_initialize();



	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_OS_from_address", &pref_count);
	}

	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* fromUserMailId = 0;
		if (PREF_ask_char_value("Mail_OS_from_address", 0, &fromUserMailId) == ITK_ok)
		{

			tc_strcat(system_comm, " -user=\"");
			tc_strcat(system_comm, fromUserMailId);
			tc_strcat(system_comm, "\" ");
		}

		if (fromUserMailId != NULL)
		{
			MEM_free(fromUserMailId);
		}
	}

	pref_count = 0;

	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_name", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		if (PREF_ask_char_value("Mail_server_name", 0, &server_name) == ITK_ok)
		{
			if (strcmp(server_name, "your mail server machine") == 0)
			{
				TC_write_syslog("File %s; Line # %d; Please set your Mail_server_name preference in your site preference file"
					, __FILE__, __LINE__);
				/* bash on just in case he really did mean that mail server name - not that I believe it */
			}
			tc_strcat(system_comm, "-server=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, server_name);
			tc_strcat(system_comm, "\" ");
		}

		if (server_name != NULL)
		{
			MEM_free(server_name);
		}
	}

	pref_count = 0;
	/* Fix for PR#1913885: check if preference is defined to specify the Mail server port*/
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_port", &pref_count);
	}
	/*Fix for PR#1913885: Read Mail_server_port preference value. If not set, default port 25 will be used. */
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* server_port = 0;
		if (PREF_ask_char_value("Mail_server_port", 0, &server_port) == ITK_ok && server_port != 0)
		{
			tc_strcat(system_comm, "-port=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, server_port);
			tc_strcat(system_comm, "\" ");

			if (server_port != NULL)
			{
				MEM_free(server_port);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_authentication_activated", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* mail_auth = 0;
		if (PREF_ask_char_value("Mail_server_authentication_activated", 0, &mail_auth) == ITK_ok && mail_auth != 0)
		{
			tc_strcat(system_comm, "-auth=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, mail_auth);
			tc_strcat(system_comm, "\" ");

			if (mail_auth != NULL)
			{
				MEM_free(mail_auth);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_authentication_passwd_location", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* mail_pwdLocation = 0;
		if (PREF_ask_char_value("Mail_server_authentication_passwd_location", 0, &mail_pwdLocation) == ITK_ok && mail_pwdLocation != 0)
		{
			tc_strcat(system_comm, "-pf=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, mail_pwdLocation);
			tc_strcat(system_comm, "\" ");

			if (mail_pwdLocation != NULL)
			{
				MEM_free(mail_pwdLocation);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_authentication_id", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* mail_authId = 0;
		if (PREF_ask_char_value("Mail_server_authentication_id", 0, &mail_authId) == ITK_ok && mail_authId != 0)
		{
			tc_strcat(system_comm, "-authId=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, mail_authId);
			tc_strcat(system_comm, "\" ");

			if (mail_authId != NULL)
			{
				MEM_free(mail_authId);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_connection_security", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* mail_connSecurity = 0;
		if (PREF_ask_char_value("Mail_server_connection_security", 0, &mail_connSecurity) == ITK_ok && mail_connSecurity != 0)
		{
			tc_strcat(system_comm, "-connSecurity=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, mail_connSecurity);
			tc_strcat(system_comm, "\" ");

			if (mail_connSecurity != NULL)
			{
				MEM_free(mail_connSecurity);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		ifail = PREF_ask_value_count("Mail_server_ssl_protocol", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		char* mail_protocol = 0;
		if (PREF_ask_char_value("Mail_server_ssl_protocol", 0, &mail_protocol) == ITK_ok && mail_protocol != 0)
		{
			tc_strcat(system_comm, "-ssltlsProtocol=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, mail_protocol);
			tc_strcat(system_comm, "\" ");

			if (mail_protocol != NULL)
			{
				MEM_free(mail_protocol);
			}
		}
	}

	pref_count = 0;
	if (ifail == ITK_ok)
	{
		PREF_ask_value_count("Mail_server_charset", &pref_count);
	}
	if ((ifail == ITK_ok) && pref_count != 0)
	{
		if (PREF_ask_char_value("Mail_server_charset", 0, &charset) == ITK_ok)
		{
			tc_strcat(system_comm, "-charset=");
			tc_strcat(system_comm, "\"");
			tc_strcat(system_comm, charset);
			tc_strcat(system_comm, "\" ");
		}
		else
		{
			tc_strcat(system_comm, "-charset=");
			tc_strcat(system_comm, "\"ISO-8859-1\" ");
		}
		if (charset != NULL)
		{
			MEM_free(charset);
		}
	}
	else
	{
		tc_strcat(system_comm, "-charset=");
		tc_strcat(system_comm, "\"ISO-8859-1\" ");
	}

	EMH_clear_errors();
	EMH_clear_protect_mark(mark);

	tc_strcat(system_comm, "-body=");
	tc_strcat(system_comm, mail_file_name);
	tc_strcat(system_comm, " ");
	printf("%s\n", system_comm);
	system(system_comm);

	/* delete temporary file here */
	remove(toListFileName);

	return ifail;



}

void PLM4_replace_chars(char* str, char chr, char chr1)
{
	int len = 0;
	len = (int)tc_strlen(str);

	//  while(len > 0 && str[len-1] == chr)
	while (len > 0 && str[len - 1])
	{
		if (str[len - 1] == chr)
			str[len - 1] = chr1;
		len--;
	}

}
int getHandlerSingleArgumentValue(TC_argument_list_t* argList, char* argName, char** argValue)
{
	int retcode = ITK_ok;
	int retvalue = 0;
	int argCount = 0;
	int		i = 0;
	char* switchflag = NULL;
	char* value = NULL;
	char* arg_name = NULL;
	char* s = NULL;

	/* Getting the Total Number of arguments for the handler*/
	argCount = TC_number_of_arguments(argList);

	//	printf("\n argCount is [%d]", argCount);

	//	printf("\n argName1 is [%s]", argName);


	for (i = 0; i < argCount; i++)
	{
		/* Getting the arguments one by one*/
		/* This Arguments contain both argument name and argument value*/
		arg_name = argList[0].arguments[i].val_union.str_value;

		//printf("\n arg_name is [%s]", arg_name);
		/* To seperate Argument Name and Argument Value*/

		//	printf("\n switchflag is [%s]", switchflag);
		//	printf("\n value is [%s]", value);
		EMH_ask_error_text(retvalue, &s);
		if (retcode == ITK_ok && strcmp(switchflag, argName) == 0)
		{
			*argValue = (char*)MEM_alloc((int)(tc_strlen(value)) + 1);
			if (*argValue != NULL)
				tc_strcpy(*argValue, value);
			MEM_free(switchflag);
			MEM_free(value);
			break;
		}
		MEM_free(switchflag);
		MEM_free(value);
	}

	return retcode;
}

