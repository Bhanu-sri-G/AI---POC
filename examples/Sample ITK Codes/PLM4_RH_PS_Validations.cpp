
#include "PLM4_RH_PS_Validations.h"



bool valObj(int countOfSecObj, tag_t* tagOfSecObj);
void splitStringforCompare1(string s, string delimiter, std::vector<std::string>& result);
bool checkIfRevIsLatest(tag_t obj);
char* validateObjInEco(int primCount, int secCount, tag_t* primObj, tag_t* secObj);
bool checkBomViewRevision(tag_t secDesignObjs);
bool checkDQMValue(tag_t secDesignObjs);
bool checkUgDataset(tag_t secDesignObjs);
bool checkBasicMatValue(tag_t secDesignObjs);


/* Main fution */
std::string deisgnObjType[] = {
"PLM4_COTS_DsgnRevision",
"PLM4_Elec_DsgnRevision",
"PLM4_Illust_DsgnRevision",
"PLM4_Mech_DsgnRevision",
"PLM4_SW_DsgnRevision",
"PLM4_Std_DsgnRevision"
};

/*Error Defination*/
#define collectionDrawing_not_present 919021
#define collectionDrawing_not_latestRev 919022
#define collectionDrawing_not_desginType 919023
#define collectionDrawing_not_presentInEco 919024
#define collectionDrawing_not_inTarget 919025
#define basic_material_not_updated 919030
#define part_not_attached_to_design 919031
#define deisgn_quality_check_not_correct 919032
#define components_not_inTarget 919074
#define components_not_presentInEco 919075

extern PLM4WFHANDLERS_API EPM_decision_t PLM4_RH_PS_Validations(EPM_rule_message_t msg)
{
	//decision
	EPM_decision_t decision = EPM_go;

	//Tag_t
	tag_t tRootTask = NULLTAG;

	//Data types
	int iFail = ITK_ok;
	int nArgumentCount = 0;
	char* cpWorkflowArgument = NULL;
	char* spArgName = NULL;
	char* spArgValue = NULL;
	char* szObjectType = NULL;
	char* attachment = NULL;
	char* function = NULL;
	char* secoundaryObjects = NULL;
	int nObjs = 0;
	tag_t* Objs = NULL;
	char* objType = NULL;
	char* displayWarning = NULL;
	displayWarning = (char*)MEM_alloc(100);
	//vectore
	std::vector<std::string> objectTypeList;



	TC_write_syslog("\n*** Entering into  PLM4_RH_PS_Validations rule handler *** \n");

	try {

		/* Getting the target object */

		/* Get arguments count */
		nArgumentCount = TC_number_of_arguments(msg.arguments);
		/* Loop through the handler arguments */
		for (int argCount = 0; argCount < nArgumentCount; argCount++)
		{
			cpWorkflowArgument = TC_next_argument(msg.arguments);

			/* Check the arguments of hanlder and copy the values to variables */
			if (tc_strcasecmp(spArgName, "include_type") == 0)
			{
				szObjectType = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
				tc_strcpy(szObjectType, spArgValue);

			}
			else if (tc_strcasecmp(spArgName, "attachment") == 0)
			{
				attachment = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
				tc_strcpy(attachment, spArgValue);

			}
			else if (tc_strcasecmp(spArgName, "function") == 0)
			{
				function = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
				tc_strcpy(function, spArgValue);

			}
			else if (tc_strcasecmp(spArgName, "displayWarning") == 0)
			{
				displayWarning = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
				tc_strcpy(displayWarning, spArgValue);

			}
			else if (tc_strcasecmp(spArgName, "secoundaryObjects") == 0) {
				secoundaryObjects = (char*)MEM_alloc(sizeof(char) * ((int)tc_strlen(spArgValue) + 1));
				tc_strcpy(secoundaryObjects, spArgValue);
			}
		}
		if (tc_strcmp(attachment, TARGET) == 0)
		{
			/* Get the target attachments count */
		}
		else if (tc_strcmp(attachment, REFERENCE) == 0)
		{
			/* Get the reference attachments count */
		}
		else {
			/* Get the target attachments count */
		}


		//looping 
		for (int cnt = 0; cnt < nObjs; cnt++)
		{

			/* Check the target object type */

			if (szObjectType != NULL)
			{
				splitStringforCompare1(szObjectType, DELIMITER, objectTypeList);
			}
			for (int i = 0; i < objectTypeList.size(); i++)
			{
				if (tc_strcasecmp(objectTypeList[i].c_str(), objType) == 0)
				{

					if (tc_strcasecmp(function, "collectionDrawingRFQ") == 0) {


						//Validating if the object if the Deisgn type if not exit the code
						char* objType2 = NULL;

						//Checking if the object is a valid Design type
						bool isObjDeisgnType = false;
						for (const std::string& validType : deisgnObjType) {
							if (tc_strcmp(objType2, validType.c_str()) == 0) {
								isObjDeisgnType = true;
								break;
							}
						}
						if (isObjDeisgnType) {

							tag_t docByRelTag = NULL;

							int countOfPrimObj = 0;
							tag_t* tagOfPrimObj = NULL;

							int countOfSecObj = 0;
							tag_t* tagOfSecObj = NULL;

							bool isObjectPrim = FALSE;
							bool isObjectSec = FALSE;
							//Finding the relation

							//Get all the primary objects with the documented by relation

							//Get all the secoundary objects with the documented by relation

							//Checking if object is Primary or Secoundary
							if (countOfPrimObj > 0) {
								isObjectSec = TRUE;
							}
							else {
								isObjectPrim = TRUE;
							}

							//If the object is primary validating if there is CD present if no then thorugh error to the user
							/* (isObjectPrim) {
								char** propDocmentedBy = NULL;
								int propCount = 0;
								if (propCount == 0) {
									char** propValue = NULL;
									int propCount = 0;
									const char* errorText = NULL;
									errorText = propValue[0];
									if (propValue != NULL) {
										MEM_free(propValue);
									}
									return EPM_nogo;
								}
								if (propDocmentedBy != NULL) {
									MEM_free(propDocmentedBy);
								}
							}*/



							bool designToCDvalidation = FALSE;
							//If Object Is Primary Validate if collection drawing is present and the collection drawing is of type pf Design
							if (isObjectPrim && countOfSecObj > 0) {
								if (valObj(countOfSecObj, tagOfSecObj)) {
									designToCDvalidation = TRUE;
								}
								if (designToCDvalidation == FALSE) {
									char** propValue = NULL;
									int propCount = 0;
									const char* errorText = NULL;
									errorText = propValue[0];
									if (propValue != NULL) {
										MEM_free(propValue);
									}
									return EPM_nogo;
								}

							}

							//If Deisgn have secoundary objects with certain relation then validated those objects are in target or else though error
							if (isObjectPrim && countOfSecObj > 0) {
								char** propDocmentedBy = NULL;
								int propCount = 0;
								if (propCount > 0) {

									int iStatusCount = 0;
									char** cpStatusList = NULL;

									if (iStatusCount == 0) {
										char* mismatchedValue = validateObjInEco(nObjs, countOfSecObj, Objs, tagOfSecObj);
										if (mismatchedValue != NULL) {
											MEM_free(mismatchedValue);
											MEM_free(propDocmentedBy);
											MEM_free(cpStatusList);
											return EPM_nogo;
										}
									}

								}

							}

							bool CDtoDeisgnValidation = FALSE;
							//If Objects Is Secoundary validate if the that the primary object is ad Deisgn or not then give error
							if (isObjectSec) {
								if (valObj(countOfPrimObj, tagOfPrimObj)) {
									CDtoDeisgnValidation = TRUE;
								}
								/*else {
									char** propValue = NULL;
									int propCount = 0;
									const char* errorText = NULL;
									errorText = propValue[0];
									if (propValue != NULL) {
										MEM_free(propValue);
									}
									return EPM_nogo;
								}*/
							}


							//Validating if the Collection drawing weather it the latest rev or not
							bool cdIsLatestRev = FALSE;
							if (CDtoDeisgnValidation == TRUE) {
								//Validate if CD id havinf and latest revision
								cdIsLatestRev = checkIfRevIsLatest(Objs[cnt]);
								if (cdIsLatestRev != TRUE) {
									char** propValue = NULL;
									int propCount = 0;
									const char* errorText = NULL;
									errorText = propValue[0];
									if (propValue != NULL) {
										MEM_free(propValue);
									}
									return EPM_nogo;
								}
								//Commented for BTO-153118
								/*char* mismatchedValue = validateObjInEco(nObjs, countOfPrimObj, Objs, tagOfPrimObj);
								if (mismatchedValue != NULL) {
									MEM_free(mismatchedValue);
									return EPM_nogo;
								}*/

							}

							if (tagOfPrimObj != NULL) {
								MEM_free(tagOfPrimObj);
							}if (tagOfSecObj != NULL) {
								MEM_free(tagOfSecObj);
							}

						}
						else {
							return EPM_go;
						}

						if (objType2 != NULL) {
							MEM_free(objType2);
						}

					}

					if (tc_strcasecmp(function, "collectionDrawingECO") == 0) {
						char* objType2 = NULL;

						if (tc_strcasecmp(objType2, "PLM4_gECORevision") == 0) {

							tag_t cmRelation = NULLTAG;
							tag_t* secDeisgnObjs = NULL;
							int secDeisgnObjCount = 0;


							for (int sec = 0; sec < secDeisgnObjCount; sec++) {

								char* objType3 = NULL;

								bool isObjDesignType = false;
								for (const std::string& validType : deisgnObjType) {
									if (tc_strcmp(objType3, validType.c_str()) == 0) {
										isObjDesignType = true;
										break;
									}
								}

								if (!isObjDesignType) {
									continue; // Skip to the next iteration
								}

								//Logic for Deisgn Check Result for Mechanical Object Start ----------->
								/*if (tc_strcasecmp(objType3, "PLM4_Mech_DsgnRevision") == 0) {
									char* designCheckValueOfMechDeisgn = NULL;

									//Getting the value of Deisgn Quality Check

									if (designCheckValueOfMechDeisgn == NULL) {
										char** propValue = NULL;
										int propCount = 0;
										const char* errorText = NULL;
										errorText = propValue[0];
										MEM_free(propValue);
										return EPM_nogo;
									}
									else {
										if (tc_strcasecmp(designCheckValueOfMechDeisgn, "OKAY") == 0 ||
											tc_strcasecmp(designCheckValueOfMechDeisgn, "WARNING") == 0 ||
											tc_strcasecmp(designCheckValueOfMechDeisgn, "2ND CHANCE") == 0 ||
											tc_strcasecmp(designCheckValueOfMechDeisgn, "INFORMATION") == 0) {
											//No action required....
											MEM_free(designCheckValueOfMechDeisgn);
										}
										else {
											char** propValue = NULL;
											int propCount = 0;
											const char* errorText = NULL;
											errorText = propValue[0];
											MEM_free(propValue);
											MEM_free(designCheckValueOfMechDeisgn);
											return EPM_nogo;
										}
									}

								}*/
								//Logic for Deisgn Check Result for Mechanical Object END ----------->

								//Logic for Part Revision Validation Start -------------->
								tag_t repForRelTag = NULLTAG;
								tag_t* tagOfPartObj = NULL;
								int countOfPartObj = 0;

								//Finding the relation

									// Get all the secondary objects with the documented by relation

								//If Count of attached part is 0 then though error
								if (countOfPartObj == 0) {
									char** propValue = NULL;
									int propCount = 0;
									const char* errorText = NULL;
									errorText = propValue[0];
									MEM_free(propValue);
									return EPM_nogo;
								}
								else {
									MEM_free(tagOfPartObj);
								}

								//Logic for Part Revision Validation End -------------->

								//Logic for collection drawing  Start ------------------>
								tag_t docByRelTag = NULL;
								int countOfPrimObj = 0;
								tag_t* tagOfPrimObj = NULL;

								int countOfSecObj = 0;
								tag_t* tagOfSecObj = NULL;

								bool isObjectPrim = FALSE;
								bool isObjectSec = FALSE;

								//Finding the relation

								// Get all the primary objects with the documented by relation

								// Get all the secondary objects with the documented by relation



								//Checking if object is Primary or Secoundary
								if (countOfPrimObj > 0) {
									isObjectSec = TRUE;
								}
								else {
									isObjectPrim = TRUE;
								}


								// If the object is primary, validate if there is CD present
								if (isObjectPrim && countOfSecObj > 0) {

									char** propDocmentedBy = NULL;
									int propCount = 0;
									if (propCount > 0) {

										char* mismatchedValue = validateObjInEco(secDeisgnObjCount, countOfSecObj, secDeisgnObjs, tagOfSecObj);
										if (mismatchedValue != NULL) {
											MEM_free(mismatchedValue);
											return EPM_nogo;
										}

									}

									MEM_free(propDocmentedBy);

								}

								// Validating if the Collection drawing is the latest revision
								bool cdIsLatestRev = FALSE;
								if (isObjectSec) {

									// Validate if CD is having the latest revision
									bool cdIsLatestRev = checkIfRevIsLatest(secDeisgnObjs[sec]);

									if (!cdIsLatestRev) {
										char** propValue = NULL;
										int propCount = 0;
										const char* errorText = NULL;
										errorText = propValue[0];
										MEM_free(propValue);
										return EPM_nogo;
									}

									char* mismatchedValue = validateObjInEco(secDeisgnObjCount, countOfPrimObj, secDeisgnObjs, tagOfPrimObj);
									if (mismatchedValue != NULL) {
										MEM_free(mismatchedValue);
										return EPM_nogo;
									}
								}

								MEM_free(tagOfPrimObj);
								MEM_free(tagOfSecObj);
								MEM_free(objType3);
							}


							MEM_free(secDeisgnObjs);
						}
						MEM_free(objType2);
					}

					if (tc_strcasecmp(function, "validateBasicMaterial") == 0) {
						char* objType2 = NULL;

						if (tc_strcasecmp(objType2, "PLM4_gECORevision") == 0) {
							tag_t cmRelation = NULLTAG;
							tag_t* secDesignObjs = NULL;
							int secDesignObjCount = 0;
							bool isPartFamily = false;


							for (int sec = 0; sec < secDesignObjCount; sec++) {
								char* objType3 = NULL;
								char* parentOrChild = NULL;


								if (secoundaryObjects != nullptr && strstr(secoundaryObjects, objType3) != nullptr) {


									if (((tc_strcmp(parentOrChild, "Parent") == 0) || (tc_strcmp(parentOrChild, "None") == 0)) && (tc_strcasecmp(objType3, "PLM4_Mech_DsgnRevision") == 0)) {

										//Function for checking if design has bvr or not
										if (!checkBomViewRevision(secDesignObjs[sec])) {
											TC_write_syslog("\n-->Designs don't have Bomview Revision");

											//Function for checking UG Datasets//
											if (!checkUgDataset(secDesignObjs[sec])) 
											{												
												bool isOnlyDrawing = checkOnlyDrawingOnAssociatedPart(secDesignObjs[sec], "Yes");
												if (isOnlyDrawing) {
													decision = EPM_go;
													TC_write_syslog("\n-->Skipping Basic Material check for Designs associated with part classified with only drawing as 'Yes'");
												}
												//Function for validating Basic Material
												else
												{
													if (!checkBasicMatValue(secDesignObjs[sec])) {
														TC_write_syslog("\n-->Basic Material value should not be empty For the Designs having UGMASTER/UGPART Datasets");
														char* propValue = NULL;
														MEM_free(propValue);
														decision = EPM_nogo;
														break;
													}
													else {
														decision = EPM_go;
													}
												}

											}
											else {
												decision = EPM_go;
											}
										}

									}
									else if (((tc_strcmp(parentOrChild, "Parent") == 0) || (tc_strcmp(parentOrChild, "None") == 0)) && (tc_strcasecmp(objType3, "PLM4_Std_DsgnRevision") == 0)) {

										//Function for checking if design has bvr or not
										if (!checkBomViewRevision(secDesignObjs[sec])) {
											TC_write_syslog("\n-->Designs don't have Bomview Revision");

											bool isOnlyDrawing = checkOnlyDrawingOnAssociatedPart(secDesignObjs[sec], "Yes");
											if (isOnlyDrawing) {
												decision = EPM_go;
												TC_write_syslog("\n-->Skipping Basic Material check for Designs associated with part classified with only drawing as 'Yes'");
											}
											//Function for validating Basic Material
											else
											{
												//Function for validating Basic Material
												if (!checkBasicMatValue(secDesignObjs[sec])) {
													TC_write_syslog("\n-->Basic Material value should not be empty For the Designs having UGMASTER/UGPART Datasets");
													char* propValue = NULL;
													MEM_free(propValue);
													decision = EPM_nogo;
													break;
												}
												else {
													decision = EPM_go;
												}
											}

										}

									}

								}
								MEM_free(objType3);
							}
							return decision;
							MEM_free(secDesignObjs);
						}
						MEM_free(objType2);
					}
					if (tc_strcasecmp(function, "validateDQMCheck") == 0) {
						char* objType2 = NULL;

						if (tc_strcasecmp(objType2, "PLM4_gECORevision") == 0) {
							tag_t cmRelation = NULLTAG;
							tag_t* secDesignObjs = NULL;
							int secDesignObjCount = 0;

							for (int sec = 0; sec < secDesignObjCount; sec++) {
								char* objType3 = NULL;
								char* parentOrChild = NULL;
								//bool isPartFamily = false;


								if (secoundaryObjects != nullptr && strstr(secoundaryObjects, objType3) != nullptr) {


									if (((tc_strcmp(parentOrChild, "Parent") == 0) || (tc_strcmp(parentOrChild, "None") == 0)) && (tc_strcasecmp(objType3, "PLM4_Mech_DsgnRevision") == 0)) {

										//Function for checking UG Datasets
										if (!checkUgDataset(secDesignObjs[sec])) {

											//Function for validating DQM
											if (!checkDQMValue(secDesignObjs[sec])) {
												TC_write_syslog("\n-->Design Quality Check value should be OKAY/INFORMATION/WARNING/2nd_OKAY");
												char* propValue = NULL;
												MEM_free(propValue);
												decision = EPM_nogo;
												break;
											}
											else {
												decision = EPM_go;
											}
										}
										else {
											decision = EPM_go;
										}

									}

								}
								MEM_free(objType3);
							}
							return decision;
							MEM_free(secDesignObjs);
						}
						MEM_free(objType2);
					}
					else if (tc_strcasecmp(function, "displayWarning") == 0) {
						decision = EPM_nogo;
					}
					else {
						decision = EPM_go;
					}
				}
			}
		}

		if (spArgName != NULL) {
			MEM_free(spArgName);
		}
		if (spArgValue != NULL) {
			MEM_free(spArgValue);
		}
		if (Objs != NULL) {
			MEM_free(Objs);
		}
		if (objType != NULL) {
			MEM_free(objType);
		}

		SAFE_SM_FREE(szObjectType);



	}
	catch (...) {
		TC_write_syslog("PLM4_RH_compare_properties rule handler : Exception \n");
		return EPM_nogo;
	}

	TC_write_syslog("*** Exiting into  PLM4_RH_PS_Validations rule handler *** \n");
	return decision;
}


/* Function to split the string by using delimiter */
void splitStringforCompare1(string s, string delimiter, std::vector<std::string>& result)
{
	result.clear();
	size_t pos_start = 0;
	size_t pos_end = 0;
	size_t delim_len = delimiter.length();
	string token;

	while ((pos_end = s.find(delimiter, pos_start)) != string::npos)
	{
		token = s.substr(pos_start, pos_end - pos_start);
		pos_start = pos_end + delim_len;
		result.push_back(token);
	}
	result.push_back(s.substr(pos_start));
}

//Function for checking if design has bvr or not
bool checkBomViewRevision(tag_t secDesignObjs) {

	int structureRevisionCount = 0;
	char** structureRevisionValues = NULL;

	if (structureRevisionCount == 0) {
		return false;
		MEM_free(structureRevisionValues);
	}
	else {
		return true;
	}
	MEM_free(structureRevisionValues);
}

//Function for checking UG Datasets
bool checkUgDataset(tag_t secDesignObjs) {
	tag_t specRelation = NULLTAG;
	tag_t* secObjs = NULL;
	int secObjCount = 0;


	if (secObjCount == 0) {
		return true;
	}
	//Looping the datasets
	for (int dts = 0; dts < secObjCount; dts++) {

		tag_t datasettype = NULLTAG;
		char* datasettypename = NULL;

		//Getting dataset type name


		//Comparing with UGMASTER/UGPART
		if ((tc_strcmp(datasettypename, "UGMASTER") == 0) || (tc_strcmp(datasettypename, "UGPART") == 0)) {
			SAFE_SM_FREE(datasettypename);
			SAFE_SM_FREE(secObjs);
			return false;
		}
		SAFE_SM_FREE(datasettypename);
	}
	SAFE_SM_FREE(secObjs);
	return true;
}

//Function for validating Basic Material
bool checkBasicMatValue(tag_t secDesignObjs) {

	char* basicMatValue = NULL;

	if (tc_strlen(basicMatValue) == 0) {
		return false;
		MEM_free(basicMatValue);
	}
	else {
		return true;
	}
}

//Function for validating DQM
bool checkDQMValue(tag_t secDesignObjs) {

	char* dqmValue = NULL;

	if ((tc_strcmp(dqmValue, "OKAY") == 0) || (tc_strcmp(dqmValue, "INFORMATION") == 0) || (tc_strcmp(dqmValue, "WARNING") == 0) || (tc_strcmp(dqmValue, "2ND_OKAY") == 0)) {
		return true;
		MEM_free(dqmValue);
	}
	else {
		return false;
	}

}

char* validateObjInEco(int primCount, int secCount, tag_t* primObj, tag_t* secObj) {


	char* mismatchedValue = (char*)MEM_alloc(1); // start with empty string
	mismatchedValue[0] = '\0';

	for (int i = 0; i < secCount; i++) {

		int iStatusCount = 0;
		char** cpStatusList = NULL;

		if (cpStatusList != NULL) {
			MEM_free(cpStatusList);
		}

		if (iStatusCount > 0) {
			continue; // Skip to the next secObj if it has a release status
		}

		char* secObjValue = NULL;
		//Getting the value of the prim obj
		bool  objectFound = FALSE;

		for (int k = 0; k < primCount; k++) {
			char* primObjValue = NULL;
			//Getting the value of the prim obj

			if (tc_strcasecmp(secObjValue, primObjValue) == 0) {
				objectFound = TRUE;
				if (primObjValue != NULL) {
					MEM_free(primObjValue);
				}
				break;
			}
			if (primObjValue != NULL) {
				MEM_free(primObjValue);
			}
		}

		if (!objectFound) {
			// Allocate memory for the result

			size_t newLen = tc_strlen(mismatchedValue) + tc_strlen(secObjValue) + 3;
			char* cpNewBuffer = (char*)MEM_realloc(mismatchedValue, newLen);
			if (cpNewBuffer == NULL) {
				if (secObjValue != NULL) MEM_free(secObjValue);
				MEM_free(mismatchedValue);
				return NULL; // or handle error
			}
			mismatchedValue = cpNewBuffer;

			if (mismatchedValue[0] != '\0') {
				tc_strcat(mismatchedValue, ", ");
			}
			tc_strcat(mismatchedValue, secObjValue);
			//char* mismatchedValue = (char*)MEM_alloc(strlen(secObjValue) + 1);
			//tc_strcpy(mismatchedValue, secObjValue);

			//MEM_free(secObjValue);
			//return mismatchedValue;
		}
		if (secObjValue != NULL) {
			MEM_free(secObjValue);
		}

	}
	if (mismatchedValue[0] != '\0') {
		return mismatchedValue;
	}
	else {
		MEM_free(mismatchedValue);
		return NULL;
	}

}


bool valObj(int countOfSecObj, tag_t* tagOfSecObj) {

	char* objType;
	//Validating if the Sec Objects are of Deisgn Type Only
	for (int i = 0; i < countOfSecObj; i++) {
		//Checking if the object is a valid Design type
		bool isObjDeisgnType = false;
		for (const std::string& validType : deisgnObjType) {
			if (tc_strcmp(objType, validType.c_str()) == 0) {
				isObjDeisgnType = true;
				break;
			}
		}

		if (isObjDeisgnType) {
			return TRUE;
		}
		else {
			return FALSE;
		}

	}
	return FALSE;
}

bool checkIfRevIsLatest(tag_t obj) {

	bool checkIfRevIsLatest = FALSE;

	char* revIDofMainObj = NULL;
	//Getting the latest revision of the object

	tag_t itemTag = NULL;
	//Asking Item of Obj

	tag_t tagOfLatestRev = NULL;
	//Getting the latest REV of the object

	char* revIDofLatestRev = NULL;
	//Getting the latest revision of the object


	if (tc_strcasecmp(revIDofMainObj, revIDofLatestRev) == 0) {
		checkIfRevIsLatest = TRUE;
	}


	if (revIDofMainObj != NULL) {
		MEM_free(revIDofMainObj);
	}if (revIDofLatestRev != NULL) {
		MEM_free(revIDofLatestRev);
	}

	return checkIfRevIsLatest;
}
