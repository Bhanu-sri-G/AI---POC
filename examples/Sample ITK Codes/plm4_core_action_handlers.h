/*
 * @file
 *   This file contains the implementation for the core custom action handlers 
 */
 /*====================================================================================================
   Date			   Description            								  Author
   ====================================================================================================
   5-May-2023      Custom action handlers code as part of BTO-50034	    Dharma Banda
   ====================================================================================================
 */
#include "PLM4_WFHandlers.h"



#ifdef __cplusplus
extern "C" {

#endif // __cplusplus
	/*Function*/
#define USER_CLASS_NAME          "User"
#define GROUP_CLASS_NAME         "Group"
#define DLIST_CLASS_NAME         "DistributionList"
#define GROUPMEMBER_CLASS_NAME   "GroupMember"
#define ERROR_MSG                "bad value in cr_action_handlers.c"
#define ALIST_CLASS_NAME         "AliasList"
#define ADDRESSLIST_CLASS_NAME   "AddressList"
#define REVIEWER_FLAG_STRING     "reviewer"
#define LEVEL_FLAG_STRING        "level"
#define ASSIGNEE_FLAG_STRING     "assignee"
#define REVTASKNAME_FLAG_STRING  "review_task_name"
#define URLSERVER_PREFERENCE  "WEB_default_site_server"

#define FLAG_RICH  "rich"
#define FLAG_DHTML "dhtml"
#define RESOURCE_POOL_ALL         "$RESOURCE_POOL_ALL"
#define RESOURCE_POOL_NONE        "$RESOURCE_POOL_NONE"
#define RESOURCE_POOL_SUBSCRIBED  "$RESOURCE_POOL_SUBSCRIBED"
#define INIT_LIST_SIZE           (16)
#define REVIEW_ATTR              "plm4_revw_comments"           
//#define REVIEW_ATTR              "plm4_Inprocess_tracker"  
	
	
	
	
	static int TC_Print_Error(const int, char**);
	static int TC_Get_ErrorText(const int, char** ppszErrorStackText);
	

	extern PLM4WFHANDLERS_API int  PLM4_AH_AssignValidationApprovers(EPM_action_message_t msg);
	extern PLM4WFHANDLERS_API int  PLM4_AH_SetLocationChange(EPM_action_message_t msg);
	extern PLM4WFHANDLERS_API int  PLM4_AH_RemoveSignoffProfile(EPM_action_message_t msg);
	extern PLM4WFHANDLERS_API int  PLM4_AH_SendVREmail(EPM_action_message_t msg);
	extern PLM4WFHANDLERS_API int PLM4_AH_AddReviewComments(EPM_action_message_t msg);
	extern PLM4WFHANDLERS_API EPM_decision_t PLM4_RH_compare_properties(EPM_rule_message_t msg);
	extern int POM_AM__set_application_bypass(logical bBypass);

	
	void PLM4_replace_chars(char* str, char chr, char chr1);
	int getHandlerSingleArgumentValue(TC_argument_list_t* argList, char* argName, char** argValue);

	int remove_signoff_profile(tag_t review_task);
		
	int parseData(char* linedata, char* delimiter, char*** data);
	char* replace_char_in_string(char* string, char to_search, char to_replace_with);
	char* getEmailAddress(tag_t user_tag);
	void clearStringArray(char** values, int n_entries);
	//void replaceStr(char str[], int strLen, char ch);
	void clearParseArray(char** inputColumns, int iCount);
	static int my_free(char* var);
	int add_resource_pool_recipients_as_per_preference(tag_t task, counted_tag_list_t* recipients);
	static int get_notify_arguments(EPM_action_message_t msg, counted_tag_list_t* recipients, counted_list_t* mail_addresses, struct __mail_attributes_s* attrs, counted_tag_list_t* respools);
	logical isResourcePoolArg(const char* value);
	static int process_aliaslist_recipient(tag_t alist, counted_list_t* mail_addresses);
	static int ask_os_address(const char* value, tag_t task, counted_tag_list_t* recipients, counted_list_t* mail_addresses, counted_tag_list_t* respools);
	int add_recipients_for_token(tag_t task, const char* token, counted_tag_list_t* recipients);
	int EPM__ask_groupmembers_for_resource_pool(tag_t res_pool, int* groupmember_count, tag_t** groupmember_tags);
	static int ask_resource_pool_preference(char** the_value);
	static int add_resourcepool_arg_recipients(char* szResourcePoolArg, counted_tag_list_t* respools, counted_tag_list_t* receiverList);
	static int get_default_group_member_for_user(tag_t user_tag, tag_t* group_member);
	static int process_group_recipient(tag_t group_tag, counted_tag_list_t* recipients);
	static int add_resourcepool_arg_recipients_as_per_preference(counted_tag_list_t* respools, counted_tag_list_t* receiverList);
	static int process_groupmember_recipient(tag_t groupmember_tag, counted_tag_list_t* recipients);
	static int write_mail_body(char* notifyMessagePref, tag_t curRev, char* tmp_file_name);
	static int mailSendOSmail(const char* subject, counted_list_t receiverList, counted_list_t ccreceiverList, const char* mail_file_name);
	void release_string_array(int count, char** list);
#ifdef __cplusplus
}
#endif
